#!/usr/bin/env python3
"""Per-model vector thresholds by percentile matching against the calibrated bge-small values.

    calibrate_thresholds.py --ref base.sqlite --db stage.sqlite --model-dir DIR [--query-prefix P] [--exp DIR]
                            [--write]

VECTOR_FLOOR (0.60) and WEAK_MATCH (0.70) were calibrated for bge-small-en-v1.5. Another model spreads
cosine similarities differently, so the same numbers mean something else; so do extra chunks (enrichment
keys raise every similarity) under the same model. For every evaluation query this takes the top-20 chunk
similarities (floor) and the best similarity (weak) under both indexes, finds the percentile the bge-small
value sits at, and returns the stage index's value at that percentile.

--write stores the result in the stage index's meta (`vector_thresholds`), where the runtime uses it while
the index holds that model (vectors.thresholds); environment and configuration still override it.
"""
from __future__ import annotations

import argparse, bisect, json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from specitout.vault.vectors import Embedder      # noqa: E402

EXP = os.path.expanduser("~/.specitout/exp")


def sims(db, model_dir, queries, prefix):
    emb = Embedder({}, {"command": os.path.expanduser("~/.specitout/bin/vg-embed"), "model": model_dir, "enabled": True})
    top1, top20 = [], []
    for q in queries:
        hits = emb.search(db, query=prefix + q, k=60)["hits"]
        best = {}
        for h in hits:
            best.setdefault(h["path"], h["score"])
        s = sorted(best.values(), reverse=True)[:20]
        if s:
            top1.append(s[0])
            top20 += s
    emb.close()
    return sorted(top1), sorted(top20)


def at_pct(xs, v):
    return bisect.bisect_left(xs, v) / len(xs)


def quant(xs, p):
    return xs[min(len(xs) - 1, max(0, int(p * len(xs))))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--db", required=True)
    ap.add_argument("--model-dir", required=True)
    ap.add_argument("--query-prefix", default="")
    ap.add_argument("--ref-prefix", default="")
    ap.add_argument("--exp", default=EXP)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    qs = [c["query"] for c in json.load(open(os.path.join(a.exp, "sets", "real.json")))]
    qs += [c["query"] for c in json.load(open(os.path.join(a.exp, "sets", "constructed.json")))]
    r1, r20 = sims(a.ref, os.path.expanduser("~/.specitout/models/bge-small-en-v1.5"), qs, a.ref_prefix)
    m1, m20 = sims(a.db, os.path.expanduser(a.model_dir), qs, a.query_prefix)
    pf, pw = at_pct(r20, 0.60), at_pct(r1, 0.70)
    model = os.path.basename(a.model_dir.rstrip("/"))
    out = {"model": model, "query_prefix": a.query_prefix,
           "floor_pct": round(pf, 3), "weak_pct": round(pw, 3),
           "VG_VECTOR_FLOOR": round(quant(m20, pf), 3), "VG_WEAK_AT": round(quant(m1, pw), 3),
           "ref_top1_median": round(quant(r1, .5), 3), "model_top1_median": round(quant(m1, .5), 3)}
    if a.write:
        out["stored"] = write(a.db, model, out, len(qs))
    print(json.dumps(out))


def write(db_path, model, result, n_queries):
    """Store the calibration in the stage index; refuse when the index holds another model's vectors."""
    import time
    from specitout.vault.db import get_meta, open_db
    from specitout.vault.vectors import store_thresholds
    db = open_db(db_path)
    try:
        held = get_meta(db, "embed_model")
        if held != model:
            sys.exit(f"--write: {db_path} holds {held} vectors, not {model}; nothing stored")
        return store_thresholds(db, model, result["VG_VECTOR_FLOOR"], result["VG_WEAK_AT"],
                                method="percentile match against bge-small-en-v1.5 (calibrate_thresholds.py)",
                                queries=n_queries, calibrated=time.strftime("%Y-%m-%d"))
    finally:
        db.close()


if __name__ == "__main__":
    main()
