#!/usr/bin/env python3
"""Build an experiment index from the frozen baseline: same notes, graph and full text, new chunks/vectors.

    build_stage_db.py --base base.sqlite --out stage.sqlite [--prefix title|lead|summary]
                      [--enrich questions.jsonl] [--enrich-fts] [--model-dir DIR]

Chunk text comes from the baseline's full-text body column (the note bodies as indexed), so every stage
sees the same notes even while the live vault changes. Vectors whose chunk hash is unchanged are reused
when the model is the baseline's; everything else is embedded with vg-embed. --enrich-fts appends the
enrichment keys to the full-text body column too. Prints timing and counts as JSON.
"""
from __future__ import annotations

import argparse, json, os, sqlite3, sys, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from specitout.vault import vectors as V          # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--prefix", default="title")
    ap.add_argument("--enrich")
    ap.add_argument("--enrich-fts", action="store_true")
    ap.add_argument("--model-dir")
    ap.add_argument("--batch", type=int, default=128)
    a = ap.parse_args()
    t0 = time.time()
    if os.path.exists(a.out):
        os.remove(a.out)
    src = sqlite3.connect(a.base)
    dst = sqlite3.connect(a.out)
    src.backup(dst)
    src.close()
    dst.row_factory = sqlite3.Row
    V.configure_chunking({"chunking": {"prefix": a.prefix, "enrichment": a.enrich}})
    base_model = dst.execute("SELECT value FROM meta WHERE key = 'embed_model'").fetchone()[0]
    model_dir = os.path.expanduser(a.model_dir) if a.model_dir else os.path.expanduser("~/.specitout/models/" + base_model)
    model = os.path.basename(model_dir.rstrip("/"))
    reuse = {}
    if model == base_model:
        reuse = {r["hash"]: r["vec"] for r in dst.execute("SELECT hash, vec FROM chunks WHERE vec IS NOT NULL")}
    paths = [r[0] for r in dst.execute("SELECT DISTINCT path FROM chunks")]
    rows, texts = [], {}
    for p in paths:
        n = dst.execute("SELECT title, keywords FROM nodes WHERE path = ?", (p,)).fetchone()
        body = dst.execute("SELECT body FROM node_fts WHERE path = ?", (p,)).fetchone()[0] or ""
        for c in V.chunk_note(n["title"], json.loads(n["keywords"] or "[]"), body, p):
            rows.append((p, c["idx"], c["heading"], c["hash"], c.get("key", False)))
            if c["hash"] not in reuse:
                texts[c["hash"]] = c.get("embed", c["text"])
    t_chunk = time.time()
    emb = V.Embedder({}, {"command": os.path.expanduser("~/.specitout/bin/vg-embed"), "model": model_dir, "enabled": True})
    hashes = list(texts)
    for i in range(0, len(hashes), a.batch):
        part = hashes[i:i + a.batch]
        for h, v in zip(part, emb.embed([texts[h] for h in part])):
            reuse[h] = v
        if (i // a.batch) % 20 == 0:
            print(f"  embedded {min(i + a.batch, len(hashes))}/{len(hashes)}  {time.time() - t_chunk:.0f} s", flush=True)
    dim = emb.dim
    emb.close()
    t_emb = time.time()
    with dst:
        dst.execute("DELETE FROM chunks")
        dst.execute("DELETE FROM note_vectors")
        dst.executemany("INSERT INTO chunks (path, idx, heading, hash, vec) VALUES (?, ?, ?, ?, ?)",
                        [(p, i, h, hs, reuse[hs]) for p, i, h, hs, _ in rows])
        for p in paths:
            vs = [V.unpack(r[0]) for r in dst.execute("SELECT vec FROM chunks WHERE path = ? ORDER BY idx", (p,))]
            dst.execute("INSERT INTO note_vectors (path, vec) VALUES (?, ?)", (p, V.mean_unit(vs)))
        dst.execute("UPDATE meta SET value = ? WHERE key = 'embed_model'", (model,))
        dst.execute("UPDATE meta SET value = ? WHERE key = 'embed_dim'", (str(dim or ""),))
        # New chunks: a calibration copied from the base describes other similarities (calibrate_thresholds.py --write)
        dst.execute("DELETE FROM meta WHERE key = ?", (V.THRESHOLDS_META,))
        fts = 0
        if a.enrich_fts and a.enrich:
            for p, in dst.execute("SELECT path FROM nodes").fetchall():
                extra = V.keys_fts_text(p)
                if extra:
                    dst.execute("UPDATE node_fts SET body = body || ? WHERE path = ?", ("\n" + extra, p))
                    fts += 1
    dst.execute("VACUUM")
    dst.close()
    print(json.dumps({"out": a.out, "prefix": a.prefix, "model": model, "dim": dim, "chunks": len(rows),
                      "key_chunks": sum(1 for r in rows if r[4]), "embedded": len(texts),
                      "fts_enriched": fts, "chunk_s": round(t_chunk - t0, 1), "embed_s": round(t_emb - t_chunk, 1),
                      "total_s": round(time.time() - t0, 1)}))


if __name__ == "__main__":
    main()
