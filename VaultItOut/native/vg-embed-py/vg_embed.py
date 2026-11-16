#!/usr/bin/env python3
"""vg-embed for Linux (R-VAULT-027, R-VAULT-044): the same JSON-lines protocol as the native macOS helper,
running the model's published model.onnx with onnxruntime and numpy, in their own virtual environment
(never imported by sio-vault). Install with VaultItOut's scripts/setup_embedder.sh.

    vg_embed.py --model <dir> [--info | --tokens TEXT]
    requests on stdin: {"texts": [...]} | {"op": "search", ...} | {"op": "pairs", ...}  (see main.swift)
"""
import base64
import json
import os
import sqlite3
import sys
import unicodedata

import numpy as np
import onnxruntime as ort


class Tokenizer:
    """BERT uncased WordPiece, identical to the macOS helper's (checked id for id)."""

    def __init__(self, vocab_path):
        with open(vocab_path, encoding="utf-8") as fh:
            self.vocab = {line.rstrip("\n"): i for i, line in enumerate(fh)}
        self.unk, self.cls, self.sep = self.vocab["[UNK]"], self.vocab["[CLS]"], self.vocab["[SEP]"]

    @staticmethod
    def _ws(c):
        return c in " \t\n\r" or unicodedata.category(c) == "Zs"

    @staticmethod
    def _ctrl(c):
        return c not in "\t\n\r" and unicodedata.category(c).startswith("C")

    @staticmethod
    def _punct(c):
        cp = ord(c)
        return 33 <= cp <= 47 or 58 <= cp <= 64 or 91 <= cp <= 96 or 123 <= cp <= 126 or unicodedata.category(c).startswith("P")

    @staticmethod
    def _cjk(cp):
        return (0x4E00 <= cp <= 0x9FFF or 0x3400 <= cp <= 0x4DBF or 0x20000 <= cp <= 0x2A6DF or 0x2A700 <= cp <= 0x2B73F
                or 0x2B740 <= cp <= 0x2B81F or 0x2B820 <= cp <= 0x2CEAF or 0xF900 <= cp <= 0xFAFF or 0x2F800 <= cp <= 0x2FA1F)

    def basic(self, text):
        out = []
        for c in text:
            cp = ord(c)
            if cp == 0 or cp == 0xFFFD or self._ctrl(c):
                continue
            out.append(" " if self._ws(c) else f" {c} " if self._cjk(cp) else c)
        tokens = []
        for word in "".join(out).split():
            word = unicodedata.normalize("NFD", word.lower())
            cur = ""
            for c in word:
                if unicodedata.category(c) == "Mn":
                    continue
                if self._punct(c):
                    if cur:
                        tokens.append(cur)
                        cur = ""
                    tokens.append(c)
                else:
                    cur += c
            if cur:
                tokens.append(cur)
        return tokens

    def encode(self, text, max_len=512):
        ids = [self.cls]
        for w in self.basic(text):
            if len(w) > 100:
                ids.append(self.unk)
            else:
                pieces, start = [], 0
                while start < len(w):
                    end, found = len(w), None
                    while start < end:
                        sub = ("##" if start else "") + w[start:end]
                        if sub in self.vocab:
                            found = self.vocab[sub]
                            break
                        end -= 1
                    if found is None:
                        pieces = [self.unk]
                        break
                    pieces.append(found)
                    start = end
                ids += pieces
            if len(ids) >= max_len - 1:
                break
        return ids[: max_len - 1] + [self.sep]


class Model:
    def __init__(self, d):
        self.tok = Tokenizer(os.path.join(d, "vocab.txt"))
        path = os.path.join(d, "model.onnx")
        self.sess = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.sess.get_inputs()}
        self.dim = self.sess.get_outputs()[0].shape[-1] or 384

    def embed(self, text):
        ids = np.array([self.tok.encode(text)], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": np.ones_like(ids), "token_type_ids": np.zeros_like(ids)}
        cls = self.sess.run(None, {k: v for k, v in feed.items() if k in self.inputs})[0][0, 0]
        return (cls / max(np.linalg.norm(cls), 1e-12)).astype("<f4")


def load(db, table, dim):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    sql = ("SELECT path, 0, '', vec FROM note_vectors WHERE vec IS NOT NULL" if table == "notes"
           else "SELECT path, idx, heading, vec FROM chunks WHERE vec IS NOT NULL")
    keys, vecs = [], []
    for p, i, h, v in con.execute(sql):
        if v is not None and len(v) == dim * 4:
            keys.append((p, i, h))
            vecs.append(np.frombuffer(v, dtype="<f4"))
    con.close()
    return keys, (np.vstack(vecs) if vecs else np.zeros((0, dim), dtype="<f4"))


def main():
    a = sys.argv[1:]
    model_dir = a[a.index("--model") + 1]
    if "--tokens" in a:
        print(json.dumps({"ids": Tokenizer(os.path.join(model_dir, "vocab.txt")).encode(a[a.index("--tokens") + 1])}))
        return
    m = Model(model_dir)
    name = os.path.basename(model_dir.rstrip("/"))
    if "--info" in a:
        print(json.dumps({"model": name, "dim": m.dim}))
        return
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            req = json.loads(line)
            op = req.get("op", "embed")
            if op == "embed":
                resp = {"dim": m.dim, "model": name,
                        "vectors": [base64.b64encode(m.embed(t).tobytes()).decode() for t in req["texts"]]}
            elif op == "search":
                q = m.embed(req["query"]) if "query" in req else np.frombuffer(base64.b64decode(req["vector"]), dtype="<f4")
                keys, mat = load(req["db"], req.get("table", "chunks"), m.dim)
                scores = mat @ q if len(keys) else np.zeros(0)
                allow = set(req["paths"]) if "paths" in req else None
                deny = set(req.get("exclude") or [])
                order = [i for i in np.argsort(-scores) if keys[i][0] not in deny and (allow is None or keys[i][0] in allow)]
                resp = {"hits": [{"path": keys[i][0], "idx": keys[i][1], "heading": keys[i][2], "score": float(scores[i])}
                                 for i in order[: req.get("k", 300)]],
                        "vector": base64.b64encode(q.tobytes()).decode(), "scanned": len(keys)}
            elif op == "pairs":
                keys, mat = load(req["db"], "notes", m.dim)
                lo, hi = req.get("min", 0.9), req.get("max", 1.01)
                sims = mat @ mat.T
                iu = np.triu_indices(len(keys), 1)
                sel = np.where((sims[iu] >= lo) & (sims[iu] < hi))[0]
                pairs = sorted(((iu[0][s], iu[1][s], float(sims[iu][s])) for s in sel), key=lambda t: -t[2])
                resp = {"pairs": [{"a": keys[i][0], "b": keys[j][0], "score": s} for i, j, s in pairs], "notes": len(keys)}
            else:
                resp = {"error": f"unknown op {op}"}
            if "id" in req:
                resp["id"] = req["id"]
        except Exception as err:
            resp = {"error": str(err)}
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
