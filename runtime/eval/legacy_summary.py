#!/usr/bin/env python3
"""Summarise run_eval.py rows per label (legacy 131-question synthetic set), counts out of n and percent.

    legacy_summary.py DATA_DIR LABEL [LABEL …]
"""
import json, os, random, statistics, sys

KINDS = ("exact", "terms", "question", "partial")


def load(d, l):
    return json.load(open(os.path.join(d, f"rows-{l}.json")))


def metrics(rows):
    pres = [r for r in rows if r["kind"] in KINDS]
    out = {"n": len(pres)}
    for k in (None,) + KINDS:
        rs = [r for r in pres if k is None or r["kind"] == k]
        tag = k or "all"
        out[tag] = {"hit1": sum(r["rank"] == 1 for r in rs), "hit5": sum(bool(r["rank"]) and r["rank"] <= 5 for r in rs),
                    "mrr": statistics.fmean([(1 / r["rank"]) if r["rank"] and r["rank"] <= 10 else 0 for r in rs]),
                    "in": sum(bool(r["in_answer"]) for r in rs), "n": len(rs),
                    "tok": statistics.median(r["answer_tokens"] for r in rs)}
    return out


def boot(a, b, key):
    random.seed(7)
    ia = {r["query"]: r for r in a if r["kind"] in KINDS}
    pairs = [(ia[r["query"]], r) for r in b if r["kind"] in KINDS and r["query"] in ia]
    f = {"hit5": lambda r: int(bool(r["rank"]) and r["rank"] <= 5), "in": lambda r: int(bool(r["in_answer"])),
         "hit1": lambda r: int(r["rank"] == 1)}[key]
    d = [f(y) - f(x) for x, y in pairs]
    ms = sorted(sum(random.choices(d, k=len(d))) for _ in range(4000))
    return sum(d), ms[100], ms[3900]


d, labels = sys.argv[1], sys.argv[2:]
rows = {l: load(d, l) for l in labels}
print("| Label | hit@1 | hit@5 | MRR@10 | in answer | terms hit@5 | question hit@5 | partial hit@5 | exact hit@5 | answer tokens (median) |")
print("|---|---|---|---|---|---|---|---|---|---|")
prev = None
for l in labels:
    m = metrics(rows[l]); a = m["all"]; n = a["n"]
    cell = lambda k: f"{a[k]} ({100 * a[k] / n:.0f}%)"
    extra = ""
    if prev:
        h5, i = boot(rows[prev], rows[l], "hit5"), boot(rows[prev], rows[l], "in")
        extra = f" Δhit@5 {h5[0]:+d} [{h5[1]:+d},{h5[2]:+d}] Δin {i[0]:+d} [{i[1]:+d},{i[2]:+d}]"
    print(f"| {l} | {cell('hit1')} | {cell('hit5')}{extra} | {a['mrr']:.3f} | {cell('in')} | " +
          " | ".join(f"{m[k]['hit5']}/{m[k]['n']}" for k in ("terms", "question", "partial", "exact")) + f" | {a['tok']:.0f} |")
    prev = l
