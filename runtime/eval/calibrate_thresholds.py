#!/usr/bin/env python3
"""Per-model vector thresholds: the weak-match level from a labelled baseline set, or both levels by
percentile matching against the calibrated bge-small values.

    calibrate_thresholds.py --baseline SET [--config C] [--write]
    calibrate_thresholds.py --ref base.sqlite --db stage.sqlite --model-dir DIR [--query-prefix P] [--exp DIR]
                            [--write]

--baseline (R-VAULT-014.C12, #38) takes a baseline set (make_baseline.py, R-VAULT-030.C7) and, for each
query, the best chunk similarity under the index the configuration names, within the query's recorded scope
and filters. With `absent` as the positive label, it chooses the weak-match level that maximises Youden's J
(the share of absent queries below the level minus the share of useful queries below it), the lowest such
level on a tie, and reports its precision and recall. --write stores it with the vector floor in effect.

VECTOR_FLOOR (0.60) and WEAK_MATCH (0.70) were calibrated for bge-small-en-v1.5. Another model spreads
cosine similarities differently, so the same numbers mean something else; so do extra chunks (enrichment
keys raise every similarity) under the same model. For every evaluation query this takes the top-20 chunk
similarities (floor) and the best similarity (weak) under both indexes, finds the percentile the bge-small
value sits at, and returns the stage index's value at that percentile.

--write stores the result in the stage index's meta (`vector_thresholds`), where the runtime uses it while
the index holds that model (vectors.thresholds); environment and configuration still override it.
"""
from __future__ import annotations

import argparse, bisect, json, os, sys, time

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
    if "--baseline" in sys.argv[1:]:
        return baseline_main(sys.argv[1:])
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


# ── the weak-match level from a baseline set (R-VAULT-014.C12) ────────────────────────────────────

def flag_figures(pairs, level: float) -> dict:
    """Weak-flag figures when every query whose best similarity is below `level` is flagged; `pairs` are
    (label, best similarity), `absent` the positive label (R-VAULT-030.C8)."""
    absent = [s for lab, s in pairs if lab == "absent"]
    useful = [s for lab, s in pairs if lab == "useful"]
    tp = sum(1 for s in absent if s < level)
    fp = sum(1 for s in useful if s < level)
    return {"level": round(level, 3), "flagged": tp + fp, "absent_flagged": tp, "useful_flagged": fp,
            "precision": round(tp / (tp + fp), 3) if tp + fp else None,
            "recall": round(tp / len(absent), 3) if absent else None,
            "youden_j": round((tp / len(absent) if absent else 0) - (fp / len(useful) if useful else 0), 3)}


def choose_level(pairs, lo: float = 0.2, hi: float = 0.8, step: float = 0.001) -> dict:
    """The level in [lo, hi] (steps of 0.001) with the highest Youden's J; the lowest one on a tie."""
    best = None
    n = int(round((hi - lo) / step))
    for i in range(n + 1):
        f = flag_figures(pairs, round(lo + i * step, 3))
        if best is None or f["youden_j"] > best["youden_j"]:
            best = f
    return best


def best_similarities(cfg: dict, rows: list) -> list:
    """(label, best chunk similarity) per baseline query, in the query's recorded scope and filters."""
    from specitout.vault.db import open_db
    from specitout.vault.query_search import _eligible_paths
    from specitout.vault.vectors import query_prefix
    db = open_db(cfg["db"], readonly=True, create=False)
    emb = Embedder(cfg)
    if not emb.available:
        sys.exit(f"--baseline needs an embedder: {emb.reason}")
    out = []
    try:
        for r in rows:
            opts = {**(r.get("args") or {}), "keyword": r.get("keyword") or None,
                    "exclude": cfg["exclude"], "dailyDir": cfg["dailyDir"], "_cfg": cfg}
            hits = emb.search(cfg["db"], query=query_prefix(cfg, emb.model) + r["query"], k=300,
                              paths=_eligible_paths(db, opts))["hits"]
            out.append({"queryId": r["queryId"], "label": r["label"], "best": round(hits[0]["score"], 3) if hits else 0.0})
    finally:
        emb.close()
        db.close()
    return out


def baseline_main(argv) -> int:
    os.environ["VG_LOG_ENABLED"] = "0"   # R-VAULT-030.C6
    ap = argparse.ArgumentParser(prog="calibrate_thresholds.py --baseline")
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--config")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    from specitout.config import load_config
    from specitout.vault.db import get_meta, open_db
    from specitout.vault.vectors import store_thresholds, thresholds
    cfg = load_config({"config": a.config} if a.config else {})
    rows = [json.loads(line) for line in open(a.baseline, encoding="utf-8") if line.strip()]
    rows = [r for r in rows if r.get("label") in ("useful", "absent")]
    sims_ = best_similarities(cfg, rows)
    pairs = [(s["label"], s["best"]) for s in sims_]
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        model, now = get_meta(db, "embed_model"), thresholds(db, cfg)
    finally:
        db.close()
    chosen = choose_level(pairs)
    out = {"set": os.path.abspath(a.baseline), "model": model, "queries": len(pairs),
           "absent": sum(1 for lab, _ in pairs if lab == "absent"),
           "useful": sum(1 for lab, _ in pairs if lab == "useful"),
           "criterion": "max Youden's J, absent positive", "chosen": chosen,
           "in_effect": flag_figures(pairs, now["weak"]), "floor": now["floor"],
           "median_best": {lab: (sorted(s for l2, s in pairs if l2 == lab)[len([1 for l2, _ in pairs if l2 == lab]) // 2]
                                 if any(l2 == lab for l2, _ in pairs) else None) for lab in ("absent", "useful")}}
    if a.write:
        db = open_db(cfg["db"])
        try:
            out["stored"] = store_thresholds(db, model, now["floor"], chosen["level"],
                                             method="baseline set, max Youden's J (calibrate_thresholds.py --baseline)",
                                             queries=len(pairs), calibrated=time.strftime("%Y-%m-%d"))
        finally:
            db.close()
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
