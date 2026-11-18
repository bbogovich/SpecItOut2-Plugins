// vg-embed — the vault's native embedder for macOS (R-VAULT-027, R-VAULT-044).
//
// A BERT encoder (bge-small-en-v1.5: 12 layers, 384 hidden, 12 heads) run on Accelerate, reading the
// model's published files directly — config.json, vocab.txt, model.safetensors — with no conversion
// step. CLS pooling, L2-normalised, exactly as the reference model.
//
//   vg-embed --model <dir> --info                 {"model": …, "dim": 384}
//   vg-embed --model <dir> [--workers N]          serve: one JSON request per stdin line,
//                                                 {"texts": ["…", …]} → {"dim":384,"vectors":["<base64 f32 LE>", …]}
//   vg-embed --model <dir> --tokens "<text>"      the token ids (for tokenizer agreement tests)
//   {"op":"rerank","query":"…","docs":["…",…]}    with a cross-encoder model (BertForSequenceClassification,
//                                                 e.g. ms-marco-MiniLM-L6-v2): one relevance logit per doc,
//                                                 {"scores":[…]} — [CLS] query [SEP] doc [SEP], pooler + classifier
//
// Called as a process by `sio-vault`, never linked into it. Standard Apple frameworks only.
// Build: scripts/build_embedder.sh (swiftc -O, Accelerate).

import Accelerate
import SQLite3
import Foundation

// MARK: - Errors and I/O

struct EmbedError: Error, CustomStringConvertible { let description: String }

func fail(_ msg: String) -> Never {
    FileHandle.standardError.write(("vg-embed: " + msg + "\n").data(using: .utf8)!)
    exit(2)
}

func emit(_ obj: [String: Any]) {
    let data = try! JSONSerialization.data(withJSONObject: obj, options: [])
    FileHandle.standardOutput.write(data)
    FileHandle.standardOutput.write("\n".data(using: .utf8)!)
}

// MARK: - safetensors

struct Tensors {
    var f32: [String: [Float]] = [:]
    var shapes: [String: [Int]] = [:]

    init(path: String) throws {
        guard let data = FileManager.default.contents(atPath: path), data.count > 8 else {
            throw EmbedError(description: "cannot read \(path)")
        }
        let headerLen = data.withUnsafeBytes { $0.loadUnaligned(fromByteOffset: 0, as: UInt64.self) }
        let hdrEnd = 8 + Int(UInt64(littleEndian: headerLen))
        guard let header = try JSONSerialization.jsonObject(with: data.subdata(in: 8..<hdrEnd)) as? [String: Any] else {
            throw EmbedError(description: "bad safetensors header")
        }
        for (name, v) in header where name != "__metadata__" {
            guard let d = v as? [String: Any], let dtype = d["dtype"] as? String, dtype == "F32",
                  let shape = d["shape"] as? [Int], let offs = d["data_offsets"] as? [Int] else { continue }
            let start = hdrEnd + offs[0], count = (offs[1] - offs[0]) / 4
            var arr = [Float](repeating: 0, count: count)
            arr.withUnsafeMutableBytes { dst in
                data.copyBytes(to: dst.bindMemory(to: UInt8.self), from: start..<(start + count * 4))
            }
            let key = name.hasPrefix("bert.") ? String(name.dropFirst(5)) : name
            f32[key] = arr
            shapes[key] = shape
        }
    }

    func get(_ name: String) throws -> [Float] {
        guard let t = f32[name] else { throw EmbedError(description: "missing tensor \(name)") }
        return t
    }
}

// MARK: - BERT uncased WordPiece tokenizer (BasicTokenizer + WordpieceTokenizer)

struct Tokenizer {
    let vocab: [String: Int32]
    let unk: Int32, cls: Int32, sep: Int32
    let maxLen = 512

    init(vocabPath: String) throws {
        guard let text = try? String(contentsOfFile: vocabPath, encoding: .utf8) else {
            throw EmbedError(description: "cannot read \(vocabPath)")
        }
        var v: [String: Int32] = [:]
        var i: Int32 = 0
        text.enumerateLines { line, _ in v[line] = i; i += 1 }
        vocab = v
        guard let u = v["[UNK]"], let c = v["[CLS]"], let s = v["[SEP]"] else {
            throw EmbedError(description: "vocab lacks [UNK]/[CLS]/[SEP]")
        }
        unk = u; cls = c; sep = s
    }

    static func isWhitespace(_ s: Unicode.Scalar) -> Bool {
        if s == " " || s == "\t" || s == "\n" || s == "\r" { return true }
        return s.properties.generalCategory == .spaceSeparator
    }

    static func isControl(_ s: Unicode.Scalar) -> Bool {
        if s == "\t" || s == "\n" || s == "\r" { return false }
        switch s.properties.generalCategory {
        case .control, .format, .surrogate, .privateUse, .unassigned: return true
        default: return false
        }
    }

    static func isPunctuation(_ s: Unicode.Scalar) -> Bool {
        let cp = s.value
        if (33...47).contains(cp) || (58...64).contains(cp) || (91...96).contains(cp) || (123...126).contains(cp) {
            return true
        }
        switch s.properties.generalCategory {
        case .connectorPunctuation, .dashPunctuation, .openPunctuation, .closePunctuation,
             .initialPunctuation, .finalPunctuation, .otherPunctuation: return true
        default: return false
        }
    }

    static func isCJK(_ cp: UInt32) -> Bool {
        return (0x4E00...0x9FFF).contains(cp) || (0x3400...0x4DBF).contains(cp) || (0x20000...0x2A6DF).contains(cp)
            || (0x2A700...0x2B73F).contains(cp) || (0x2B740...0x2B81F).contains(cp) || (0x2B820...0x2CEAF).contains(cp)
            || (0xF900...0xFAFF).contains(cp) || (0x2F800...0x2FA1F).contains(cp)
    }

    func basicTokens(_ text: String) -> [String] {
        // clean, isolate CJK, split on whitespace
        var cleaned = String.UnicodeScalarView()
        for s in text.unicodeScalars {
            if s.value == 0 || s.value == 0xFFFD || Tokenizer.isControl(s) { continue }
            if Tokenizer.isWhitespace(s) { cleaned.append(" "); continue }
            if Tokenizer.isCJK(s.value) { cleaned.append(" "); cleaned.append(s); cleaned.append(" "); continue }
            cleaned.append(s)
        }
        var out: [String] = []
        for word in String(cleaned).split(separator: " ", omittingEmptySubsequences: true) {
            // lower case, strip accents (NFD, drop Mn), split on punctuation
            let lowered = String(word).lowercased().decomposedStringWithCanonicalMapping
            var cur = String.UnicodeScalarView()
            for s in lowered.unicodeScalars {
                if s.properties.generalCategory == .nonspacingMark { continue }
                if Tokenizer.isPunctuation(s) {
                    if !cur.isEmpty { out.append(String(cur)); cur = String.UnicodeScalarView() }
                    out.append(String(s))
                } else {
                    cur.append(s)
                }
            }
            if !cur.isEmpty { out.append(String(cur)) }
        }
        return out
    }

    func wordPiece(_ word: String, into ids: inout [Int32]) {
        let scalars = Array(word.unicodeScalars)
        if scalars.count > 100 { ids.append(unk); return }
        var pieces: [Int32] = []
        var start = 0
        while start < scalars.count {
            var end = scalars.count
            var found: Int32? = nil
            while start < end {
                var sub = String(String.UnicodeScalarView(scalars[start..<end]))
                if start > 0 { sub = "##" + sub }
                if let id = vocab[sub] { found = id; break }
                end -= 1
            }
            guard let id = found else { ids.append(unk); return }
            pieces.append(id)
            start = end
        }
        ids.append(contentsOf: pieces)
    }

    /// Word pieces of `text` without [CLS]/[SEP], at most `limit` of them.
    func pieces(_ text: String, limit: Int) -> [Int32] {
        var ids: [Int32] = []
        for w in basicTokens(text) {
            wordPiece(w, into: &ids)
            if ids.count >= limit { break }
        }
        return ids.count > limit ? Array(ids[0..<limit]) : ids
    }

    /// A cross-encoder pair: [CLS] query [SEP] doc [SEP] with token types 0 then 1, at most maxLen tokens
    /// (the query keeps up to 64 pieces; the doc is cut to fit).
    func encodePair(_ query: String, _ doc: String) -> (ids: [Int32], types: [Int32]) {
        let q = pieces(query, limit: 64)
        let d = pieces(doc, limit: maxLen - q.count - 3)
        let ids = [cls] + q + [sep] + d + [sep]
        let types = [Int32](repeating: 0, count: q.count + 2) + [Int32](repeating: 1, count: d.count + 1)
        return (ids, types)
    }

    func encode(_ text: String) -> [Int32] {
        var ids: [Int32] = [cls]
        for w in basicTokens(text) {
            wordPiece(w, into: &ids)
            if ids.count >= maxLen - 1 { break }
        }
        if ids.count > maxLen - 1 { ids = Array(ids[0..<(maxLen - 1)]) }
        ids.append(sep)
        return ids
    }
}

// MARK: - BERT encoder

struct Layer {
    let q, qb, k, kb, v, vb, ao, aob, ln1g, ln1b, i, ib, o, ob, ln2g, ln2b: [Float]
}

final class Bert {
    let hidden: Int, heads: Int, inter: Int, eps: Float
    let word, pos, type0, type1, lng, lnb: [Float]
    let layers: [Layer]
    /// Present only in a sequence-classification (cross-encoder) checkpoint.
    let poolW, poolB, clsW, clsB: [Float]?

    init(dir: String) throws {
        guard let cfgData = FileManager.default.contents(atPath: dir + "/config.json"),
              let cfg = try JSONSerialization.jsonObject(with: cfgData) as? [String: Any] else {
            throw EmbedError(description: "cannot read \(dir)/config.json")
        }
        hidden = cfg["hidden_size"] as? Int ?? 384
        heads = cfg["num_attention_heads"] as? Int ?? 12
        inter = cfg["intermediate_size"] as? Int ?? 1536
        eps = Float(cfg["layer_norm_eps"] as? Double ?? 1e-12)
        let nLayers = cfg["num_hidden_layers"] as? Int ?? 12
        let t = try Tensors(path: dir + "/model.safetensors")
        word = try t.get("embeddings.word_embeddings.weight")
        pos = try t.get("embeddings.position_embeddings.weight")
        let types = try t.get("embeddings.token_type_embeddings.weight")
        let hs = cfg["hidden_size"] as? Int ?? 384
        type0 = Array(types[0..<hs])
        type1 = types.count >= 2 * hs ? Array(types[hs..<(2 * hs)]) : type0
        poolW = try? t.get("pooler.dense.weight"); poolB = try? t.get("pooler.dense.bias")
        clsW = try? t.get("classifier.weight"); clsB = try? t.get("classifier.bias")
        lng = try t.get("embeddings.LayerNorm.weight")
        lnb = try t.get("embeddings.LayerNorm.bias")
        var ls: [Layer] = []
        for l in 0..<nLayers {
            let p = "encoder.layer.\(l)."
            ls.append(Layer(
                q: try t.get(p + "attention.self.query.weight"), qb: try t.get(p + "attention.self.query.bias"),
                k: try t.get(p + "attention.self.key.weight"), kb: try t.get(p + "attention.self.key.bias"),
                v: try t.get(p + "attention.self.value.weight"), vb: try t.get(p + "attention.self.value.bias"),
                ao: try t.get(p + "attention.output.dense.weight"), aob: try t.get(p + "attention.output.dense.bias"),
                ln1g: try t.get(p + "attention.output.LayerNorm.weight"), ln1b: try t.get(p + "attention.output.LayerNorm.bias"),
                i: try t.get(p + "intermediate.dense.weight"), ib: try t.get(p + "intermediate.dense.bias"),
                o: try t.get(p + "output.dense.weight"), ob: try t.get(p + "output.dense.bias"),
                ln2g: try t.get(p + "output.LayerNorm.weight"), ln2b: try t.get(p + "output.LayerNorm.bias")))
        }
        layers = ls
    }

    /// Y[n×out] = X[n×inDim] · Wᵀ + b, with W stored [out×inDim] row-major (PyTorch Linear).
    func linear(_ x: UnsafePointer<Float>, _ n: Int, _ inDim: Int, _ w: [Float], _ b: [Float], _ out: Int,
                _ y: UnsafeMutablePointer<Float>) {
        for r in 0..<n { (y + r * out).update(from: b, count: out) }
        w.withUnsafeBufferPointer { wp in
            cblas_sgemm(CblasRowMajor, CblasNoTrans, CblasTrans, Int32(n), Int32(out), Int32(inDim),
                        1, x, Int32(inDim), wp.baseAddress!, Int32(inDim), 1, y, Int32(out))
        }
    }

    func layerNorm(_ x: UnsafeMutablePointer<Float>, _ n: Int, _ g: [Float], _ b: [Float]) {
        let h = hidden
        for r in 0..<n {
            let row = x + r * h
            var mean: Float = 0, sq: Float = 0
            vDSP_meanv(row, 1, &mean, vDSP_Length(h))
            var negMean = -mean
            vDSP_vsadd(row, 1, &negMean, row, 1, vDSP_Length(h))
            vDSP_measqv(row, 1, &sq, vDSP_Length(h))
            var inv = 1 / sqrtf(sq + eps)
            vDSP_vsmul(row, 1, &inv, row, 1, vDSP_Length(h))
            vDSP_vmul(row, 1, g, 1, row, 1, vDSP_Length(h))
            vDSP_vadd(row, 1, b, 1, row, 1, vDSP_Length(h))
        }
    }

    var isCrossEncoder: Bool { poolW != nil && clsW != nil }

    /// Relevance logit of a cross-encoder pair: CLS → pooler (dense + tanh) → classifier.
    func score(_ ids: [Int32], _ types: [Int32]) -> Float {
        let h = hidden
        let x = encode(ids, types)
        var pooled = [Float](repeating: 0, count: h)
        Array(x[0..<h]).withUnsafeBufferPointer { cp in
            pooled.withUnsafeMutableBufferPointer { linear(cp.baseAddress!, 1, h, poolW!, poolB!, h, $0.baseAddress!) }
        }
        for j in 0..<h { pooled[j] = tanhf(pooled[j]) }
        var logit: Float = 0
        vDSP_dotpr(pooled, 1, clsW!, 1, &logit, vDSP_Length(h))
        return logit + clsB![0]
    }

    func embed(_ ids: [Int32]) -> [Float] {
        let h = hidden
        let x = encode(ids, [Int32](repeating: 0, count: ids.count))
        var cls = Array(x[0..<h])   // CLS pooling, then L2 normalisation
        var norm: Float = 0
        vDSP_svesq(cls, 1, &norm, vDSP_Length(h))
        var inv = 1 / max(sqrtf(norm), 1e-12)
        vDSP_vsmul(cls, 1, &inv, &cls, 1, vDSP_Length(h))
        return cls
    }

    /// The final hidden states, n × hidden.
    func encode(_ ids: [Int32], _ types: [Int32]) -> [Float] {
        let n = ids.count, h = hidden, dh = h / heads
        var x = [Float](repeating: 0, count: n * h)
        for (r, id) in ids.enumerated() {
            let tt = types[r] == 0 ? type0 : type1
            for c in 0..<h { x[r * h + c] = word[Int(id) * h + c] + pos[r * h + c] + tt[c] }
        }
        var q = [Float](repeating: 0, count: n * h), k = q, v = q, ctx = q, tmp = q
        var scores = [Float](repeating: 0, count: n * n)
        var mid = [Float](repeating: 0, count: n * inter)
        let scale = 1 / sqrtf(Float(dh))
        x.withUnsafeMutableBufferPointer { xp in
            layerNorm(xp.baseAddress!, n, lng, lnb)
            for L in layers {
                q.withUnsafeMutableBufferPointer { linear(xp.baseAddress!, n, h, L.q, L.qb, h, $0.baseAddress!) }
                k.withUnsafeMutableBufferPointer { linear(xp.baseAddress!, n, h, L.k, L.kb, h, $0.baseAddress!) }
                v.withUnsafeMutableBufferPointer { linear(xp.baseAddress!, n, h, L.v, L.vb, h, $0.baseAddress!) }
                for hd in 0..<heads {
                    q.withUnsafeBufferPointer { qp in k.withUnsafeBufferPointer { kp in scores.withUnsafeMutableBufferPointer { sp in
                        cblas_sgemm(CblasRowMajor, CblasNoTrans, CblasTrans, Int32(n), Int32(n), Int32(dh), scale,
                                    qp.baseAddress! + hd * dh, Int32(h), kp.baseAddress! + hd * dh, Int32(h),
                                    0, sp.baseAddress!, Int32(n))
                    }}}
                    for r in 0..<n {   // row softmax
                        var mx: Float = -.infinity
                        for c in 0..<n { mx = max(mx, scores[r * n + c]) }
                        var sum: Float = 0
                        for c in 0..<n { let e = expf(scores[r * n + c] - mx); scores[r * n + c] = e; sum += e }
                        for c in 0..<n { scores[r * n + c] /= sum }
                    }
                    scores.withUnsafeBufferPointer { sp in v.withUnsafeBufferPointer { vp in ctx.withUnsafeMutableBufferPointer { cp in
                        cblas_sgemm(CblasRowMajor, CblasNoTrans, CblasNoTrans, Int32(n), Int32(dh), Int32(n), 1,
                                    sp.baseAddress!, Int32(n), vp.baseAddress! + hd * dh, Int32(h),
                                    0, cp.baseAddress! + hd * dh, Int32(h))
                    }}}
                }
                tmp.withUnsafeMutableBufferPointer { tp in
                    ctx.withUnsafeBufferPointer { linear($0.baseAddress!, n, h, L.ao, L.aob, h, tp.baseAddress!) }
                    vDSP_vadd(tp.baseAddress!, 1, xp.baseAddress!, 1, xp.baseAddress!, 1, vDSP_Length(n * h))
                }
                layerNorm(xp.baseAddress!, n, L.ln1g, L.ln1b)
                mid.withUnsafeMutableBufferPointer { mp in
                    linear(xp.baseAddress!, n, h, L.i, L.ib, inter, mp.baseAddress!)
                    for j in 0..<(n * inter) {   // exact (erf) GELU, as the reference
                        let a = mp[j]
                        mp[j] = 0.5 * a * (1 + erff(a * 0.70710678118654752))
                    }
                    tmp.withUnsafeMutableBufferPointer { tp in
                        linear(mp.baseAddress!, n, inter, L.o, L.ob, h, tp.baseAddress!)
                        vDSP_vadd(tp.baseAddress!, 1, xp.baseAddress!, 1, xp.baseAddress!, 1, vDSP_Length(n * h))
                    }
                }
                layerNorm(xp.baseAddress!, n, L.ln2g, L.ln2b)
            }
        }
        return x
    }
}

// MARK: - vector scans over the vault index (read-only)

/// Rows of `table` (`chunks`: path, idx, heading, vec; `note_vectors`: path, vec) with a vector.
func loadVectors(db path: String, table: String, dim: Int) throws -> (keys: [(String, Int, String)], mat: [Float]) {
    var db: OpaquePointer?
    guard sqlite3_open_v2(path, &db, SQLITE_OPEN_READONLY, nil) == SQLITE_OK else {
        throw EmbedError(description: "cannot open \(path)")
    }
    defer { sqlite3_close(db) }
    let sql = table == "notes" ? "SELECT path, 0, '', vec FROM note_vectors WHERE vec IS NOT NULL"
                               : "SELECT path, idx, heading, vec FROM chunks WHERE vec IS NOT NULL"
    var st: OpaquePointer?
    guard sqlite3_prepare_v2(db, sql, -1, &st, nil) == SQLITE_OK else {
        throw EmbedError(description: "query failed: \(String(cString: sqlite3_errmsg(db)))")
    }
    defer { sqlite3_finalize(st) }
    var keys: [(String, Int, String)] = []
    var mat: [Float] = []
    while sqlite3_step(st) == SQLITE_ROW {
        guard sqlite3_column_bytes(st, 3) == dim * 4, let blob = sqlite3_column_blob(st, 3) else { continue }
        keys.append((String(cString: sqlite3_column_text(st, 0)), Int(sqlite3_column_int(st, 1)),
                     String(cString: sqlite3_column_text(st, 2))))
        let p = blob.assumingMemoryBound(to: Float.self)
        mat.append(contentsOf: UnsafeBufferPointer(start: p, count: dim))
    }
    return (keys, mat)
}

func decodeVector(_ b64: String) -> [Float]? {
    guard let d = Data(base64Encoded: b64), d.count % 4 == 0 else { return nil }
    return d.withUnsafeBytes { Array($0.bindMemory(to: Float.self)) }
}

/// {"op":"search","db":…,"table":"chunks"|"notes","query":"…"|"vector":"<b64>","k":N,"paths":[…]?,"exclude":[…]?}
func search(_ req: [String: Any]) throws -> [String: Any] {
    guard let dbPath = req["db"] as? String else { throw EmbedError(description: "search needs db") }
    let dim = bert.hidden
    var q: [Float]
    if let text = req["query"] as? String { q = bert.embed(tokenizer.encode(text)) }
    else if let b = req["vector"] as? String, let v = decodeVector(b), v.count == dim { q = v }
    else { throw EmbedError(description: "search needs query or vector") }
    let (keys, mat) = try loadVectors(db: dbPath, table: (req["table"] as? String) ?? "chunks", dim: dim)
    let n = keys.count
    var scores = [Float](repeating: 0, count: n)
    if n > 0 {
        mat.withUnsafeBufferPointer { mp in
            cblas_sgemv(CblasRowMajor, CblasNoTrans, Int32(n), Int32(dim), 1, mp.baseAddress!, Int32(dim),
                        q, 1, 0, &scores, 1)
        }
    }
    let allow = (req["paths"] as? [String]).map(Set.init)
    let deny = Set((req["exclude"] as? [String]) ?? [])
    let k = (req["k"] as? Int) ?? 300
    var order = Array(0..<n).filter { i in
        let p = keys[i].0
        return !deny.contains(p) && (allow == nil || allow!.contains(p))
    }
    order.sort { scores[$0] > scores[$1] }
    let hits: [[String: Any]] = order.prefix(k).map {
        ["path": keys[$0].0, "idx": keys[$0].1, "heading": keys[$0].2, "score": Double(scores[$0])]
    }
    let qb = q.withUnsafeBufferPointer { Data(buffer: $0).base64EncodedString() }
    return ["hits": hits, "vector": qb, "scanned": n]
}

/// {"op":"pairs","db":…,"min":0.90,"max":1.0} — note pairs by note-vector cosine, highest first.
func pairs(_ req: [String: Any]) throws -> [String: Any] {
    guard let dbPath = req["db"] as? String else { throw EmbedError(description: "pairs needs db") }
    let lo = Float((req["min"] as? Double) ?? 0.9), hi = Float((req["max"] as? Double) ?? 1.01)
    let dim = bert.hidden
    let (keys, mat) = try loadVectors(db: dbPath, table: "notes", dim: dim)
    let n = keys.count, block = 256
    var out: [(Int, Int, Float)] = []
    var buf = [Float](repeating: 0, count: block * n)
    mat.withUnsafeBufferPointer { mp in
        var r0 = 0
        while r0 < n {
            let rows = min(block, n - r0)
            cblas_sgemm(CblasRowMajor, CblasNoTrans, CblasTrans, Int32(rows), Int32(n), Int32(dim), 1,
                        mp.baseAddress! + r0 * dim, Int32(dim), mp.baseAddress!, Int32(dim), 0, &buf, Int32(n))
            for r in 0..<rows {
                let i = r0 + r
                for j in (i + 1)..<max(i + 1, n) where j > i {
                    let s = buf[r * n + j]
                    if s >= lo && s < hi { out.append((i, j, s)) }
                }
            }
            r0 += rows
        }
    }
    out.sort { $0.2 > $1.2 }
    return ["pairs": out.map { ["a": keys[$0.0].0, "b": keys[$0.1].0, "score": Double($0.2)] }, "notes": n]
}

// MARK: - main

var args = Array(CommandLine.arguments.dropFirst())
func opt(_ name: String) -> String? {
    guard let i = args.firstIndex(of: name), i + 1 < args.count else { return nil }
    return args[i + 1]
}
guard let modelDir = opt("--model") else { fail("--model <dir> is required") }
let modelId = URL(fileURLWithPath: modelDir).lastPathComponent

if let text = opt("--tokens") {
    do {
        let tok = try Tokenizer(vocabPath: modelDir + "/vocab.txt")
        emit(["ids": tok.encode(text).map { Int($0) }])
    } catch { fail("\(error)") }
    exit(0)
}

let tokenizer: Tokenizer
let bert: Bert
do {
    tokenizer = try Tokenizer(vocabPath: modelDir + "/vocab.txt")
    bert = try Bert(dir: modelDir)
} catch { fail("\(error)") }

if args.contains("--info") {
    emit(["model": modelId, "dim": bert.hidden])
    exit(0)
}

let workers = max(1, Int(opt("--workers") ?? "") ?? ProcessInfo.processInfo.activeProcessorCount)
while let line = readLine(strippingNewline: true) {
    if line.isEmpty { continue }
    guard let data = line.data(using: .utf8),
          let req = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else {
        emit(["error": "expected one JSON object per line"])
        continue
    }
    if let op = req["op"] as? String, op == "rerank" {
        guard bert.isCrossEncoder else { emit(["error": "rerank needs a cross-encoder model (pooler + classifier)"]); continue }
        guard let query = req["query"] as? String, let docs = req["docs"] as? [String] else {
            emit(["error": "expected {\"op\":\"rerank\",\"query\":\"…\",\"docs\":[\"…\"]}"]); continue
        }
        var scores = [Double](repeating: 0, count: docs.count)
        let lock = NSLock()
        DispatchQueue.concurrentPerform(iterations: docs.count) { idx in
            let pair = tokenizer.encodePair(query, docs[idx])
            let s = Double(bert.score(pair.ids, pair.types))
            lock.lock(); scores[idx] = s; lock.unlock()
        }
        var resp: [String: Any] = ["model": modelId, "scores": scores]
        if let id = req["id"] { resp["id"] = id }
        emit(resp)
        continue
    }
    if let op = req["op"] as? String, op != "embed" {
        do {
            var resp = op == "search" ? try search(req) : op == "pairs" ? try pairs(req)
                : ["error": "unknown op \(op)"]
            if let id = req["id"] { resp["id"] = id }
            emit(resp)
        } catch { emit(["error": "\(error)"]) }
        continue
    }
    guard let texts = req["texts"] as? [String] else {
        emit(["error": "expected {\"texts\": [\"…\"]}"])
        continue
    }
    var out = [String](repeating: "", count: texts.count)
    let lock = NSLock()
    DispatchQueue.concurrentPerform(iterations: texts.count) { idx in
        let vec = bert.embed(tokenizer.encode(texts[idx]))
        let b64 = vec.withUnsafeBufferPointer { Data(buffer: $0).base64EncodedString() }
        lock.lock(); out[idx] = b64; lock.unlock()
    }
    _ = workers
    var resp: [String: Any] = ["dim": bert.hidden, "model": modelId, "vectors": out]
    if let id = req["id"] { resp["id"] = id }
    emit(resp)
}
