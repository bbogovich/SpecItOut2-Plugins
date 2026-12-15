#!/usr/bin/env python3
"""Staged retrieval evaluation on real and constructed query sets (vault improvement experiments).

    stage_eval.py run    --label L --pkg PKG --db DB [--env K=V …] [--alts FILE] [--exp DIR]
    stage_eval.py judge  [--exp DIR] [--model M] [--url U] [--workers 4]
    stage_eval.py report --labels A,B,… [--exp DIR] [--out FILE]

`run` answers every query the way the CLI does — a scoped `context` call shaped by `--brief`, or `search`
for queries that were logged as searches — in a subprocess importing PKG/specitout, and writes
<exp>/rows/<label>.json: ranked matches, linked notes, the top 10 seeds, answer tokens, latency.
`judge` grades every (query, note) pair any run returned that has no grade yet, with a local LLM
(0 not relevant, 1 partly, 2 answers it), cached in <exp>/qrels.json — pooled relevance, so a correct
note that is not the constructed target still counts. `report` prints metrics per label and the change
from the previous label, with paired-bootstrap intervals.

Sets (<exp>/sets): real.json (distinct logged queries, scope as logged, feedback questions and useful
notes) and constructed.json (cross-project queries with one target note each).
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import time

import eval_common as C

EXP = os.path.expanduser("~/.specitout/exp")

WORKER = r'''
import json, os, sys, time
pkg, db_path, cases_path, out_path = sys.argv[1:5]
sys.path.insert(0, pkg)
os.environ["VG_LOG_ENABLED"] = "0"
from specitout.vault import query as Q
from specitout.vault.db import open_db
from specitout.vault.brief import brief_context
from specitout.config import load_config
cfg = load_config({"db": db_path}); cfg["db"] = db_path
db = open_db(db_path, readonly=True, create=False)
from specitout.vault.vectors import Embedder
emb = Embedder(cfg)
base = {"exclude": cfg["exclude"], "dailyDir": cfg["dailyDir"], "_cfg": cfg, "_embedder": emb}
cases = json.load(open(cases_path))
# warm-up: start the embedder, touch the index
Q.context(db, "warm up query", dict(base))
rows = []
for c in cases:
    opts = dict(base)
    if c.get("keyword"): opts["keyword"] = c["keyword"]
    if c.get("project"): opts["project"] = c["project"]
    if c.get("alts"): opts["also"] = c["alts"]
    q = c["query"]
    t0 = time.perf_counter()
    if c.get("command") == "search":
        fn = Q.recency_search if Q.recency_question(q) else Q.search
        res = Q.search_signal(db, q, opts, fn(db, q, opts))
        shaped = res
        matches = [r["path"] for r in (res.get("results") or [])]
        linked = []
    else:
        res = Q.context(db, q, opts)
        shaped = brief_context(res) if "error" not in res else res
        matches = [m["path"] for m in (shaped.get("matches") or [])]
        linked = [m["path"] for m in (shaped.get("linked") or [])]
    ms = (time.perf_counter() - t0) * 1000
    t1 = time.perf_counter()
    try:
        seeds, info = Q._hybrid_seeds(db, q, {**opts}, 10)
        seed_paths = [r["path"] for r in (seeds.get("results") or [])]
    except Exception as err:
        seed_paths = []
    seed_ms = (time.perf_counter() - t1) * 1000
    text = json.dumps(shaped, ensure_ascii=False, default=lambda o: None)
    ret = shaped.get("retrieval") or {}
    rows.append({"id": c["id"], "matches": matches, "linked": linked, "seeds": seed_paths,
                 "chars": len(text), "tokens": round(len(text) / 3.6), "ms": round(ms, 1),
                 "seed_ms": round(seed_ms, 1), "weak": bool(ret.get("weak_match") or shaped.get("weak_match")),
                 "error": res.get("error")})
emb.close()
json.dump(rows, open(out_path, "w"))
'''


def load_sets(exp):
    out = []
    for name, tag in (("real.json", "R"), ("constructed.json", "P")):
        p = os.path.join(exp, "sets", name)
        if os.path.exists(p):
            for c in json.load(open(p)):
                c["set"] = tag
                out.append(c)
    return out


def cmd_run(a):
    cases = load_sets(a.exp)
    if a.alts:
        alts = json.load(open(a.alts))
        for c in cases:
            if c["id"] in alts:
                c["alts"] = alts[c["id"]]
    out, t0 = C.run_cases(a.exp, a.label, cases, WORKER, a.pkg, a.db, a.env)
    C.save_label(a.exp, a.label, {"pkg": a.pkg, "db": a.db, "env": a.env or [], "alts": a.alts,
                                  "ts": C.now(), "seconds": round(time.time() - t0, 1)})
    print(f"{a.label}: {len(cases)} queries in {time.time() - t0:.0f} s -> {out}")


# ── judging ──────────────────────────────────────────────────────────────────

JUDGE_SYSTEM = """You judge search results for a developer's personal knowledge vault. Given what the
searcher needed and a numbered list of notes (title, summary and opening text), grade every note:
2 = it answers the need or is the note the searcher was looking for;
1 = partly relevant: same specific subject and useful context, but not the answer;
0 = not relevant: a different subject, or only shares generic words or the same broad area.
Judge the specific need, not the general topic: a note about the same project but a different problem is 0.
Return only JSON: {"grades": [{"n": <number>, "g": <0|1|2>}, ...]} with one entry per note."""


def _note_cards(db_path, paths):
    con = C.open_ro(db_path)
    cards = {p: C.note_fields(con, p) for p in paths}
    con.close()
    return cards


def _need(c):
    if c["set"] == "P":
        return c["intent"]
    if c.get("questions"):
        return c["questions"][0]
    return "(not stated; infer it from the query)"


def cmd_judge(a):
    cases = {c["id"]: c for c in load_sets(a.exp)}
    qp, qrels = C.load_qrels(a.exp)
    pool = C.pool_rows(a.exp, lambda r: r["matches"][:5] + r["linked"] + r["seeds"][:5])
    for qid, c in cases.items():          # feedback-useful notes and constructed targets are judged too
        s = pool.setdefault(qid, [])
        for p in c.get("useful", []) + ([c["target"]] if c.get("target") else []):
            if p not in s:
                s.append(p)

    def prepare(qid, paths):
        c = cases[qid]
        cards = _note_cards(a.db, paths)
        scope = c.get("project") or c.get("keyword") or "none"

        def user_of(chunk):
            lines = [f"Query typed: {c['query']}", f"Search scope (project or keyword): {scope}",
                     f"What the searcher needed: {_need(c)}", "", "Notes:"]
            for n, p in enumerate(chunk, 1):
                k = cards[p]
                lines.append(f"[{n}] {k['title']} (path {p}; type {k['type'] or '-'}; project {k['project'] or '-'})\n"
                             f"    summary: {k['summary']}\n    opening: {k['body']}")
            return "\n".join(lines)
        return user_of

    C.judge_loop(pool, cases, qrels, qp, a, JUDGE_SYSTEM, prepare)


# ── metrics ──────────────────────────────────────────────────────────────────

def per_query(rows, cases, qrels):
    out = {}
    for r in rows:
        c = cases.get(r["id"])
        if not c:
            continue
        q = qrels.get(r["id"], {})
        g = lambda p: q.get(p)
        answer = list(dict.fromkeys(r["matches"] + r["linked"]))
        judged = [p for p in answer if g(p) is not None]
        rel = [p for p in judged if g(p) >= 1]
        top = r["matches"][:3]
        ideal = sorted((v for v in q.values()), reverse=True)[:5]
        seeds5 = [g(p) or 0 for p in r["seeds"][:5]]
        m = {
            "set": c["set"],
            "s1": int(bool(r["matches"]) and (g(r["matches"][0]) or 0) >= 1),        # top match relevant
            "s1_strong": int(bool(r["matches"]) and (g(r["matches"][0]) or 0) >= 2),
            "s3": int(any((g(p) or 0) >= 1 for p in top)),                             # any of the 3 matches
            "p_matches": (sum((g(p) or 0) >= 1 for p in top) / len(top)) if top else 0.0,
            "rel": len(rel), "nonrel": len(judged) - len(rel), "answer_n": len(answer),
            "ndcg5": (C.dcg(seeds5) / C.dcg(ideal)) if ideal and C.dcg(ideal) > 0 else 0.0,
            "tokens": r["tokens"], "ms": r["ms"], "seed_ms": r["seed_ms"],
        }
        if c.get("useful"):
            m["useful_recall"] = sum(p in answer for p in c["useful"]) / len(c["useful"])
        if c.get("target"):
            t = c["target"]
            rank = r["seeds"].index(t) + 1 if t in r["seeds"] else None
            m.update({"hit1": int(rank == 1), "hit5": int(bool(rank) and rank <= 5),
                      "mrr": 1 / rank if rank else 0.0, "in_answer": int(t in answer)})
        out[r["id"]] = m
    return out


METRICS = [("s1", "top match relevant", "%"), ("s1_strong", "top match answers (grade 2)", "%"),
           ("s3", "a relevant note in the 3 matches", "%"), ("p_matches", "precision of the 3 matches", "%"),
           ("ndcg5", "nDCG@5 of seeds (graded)", "f"), ("rel", "relevant notes per answer", "f"),
           ("nonrel", "not-relevant notes per answer", "f"), ("useful_recall", "feedback-useful notes in answer", "%"),
           ("hit1", "target hit@1", "%"), ("hit5", "target hit@5", "%"), ("mrr", "target MRR@10", "f"),
           ("in_answer", "target in answer", "%"), ("tokens", "answer tokens (mean)", "i"),
           ("ms", "query latency ms (mean, warm)", "i")]


def cmd_report(a):
    cases = {c["id"]: c for c in load_sets(a.exp)}
    qrels = json.load(open(os.path.join(a.exp, "qrels.json")))
    labels = a.labels.split(",")
    pq = {l: per_query(json.load(open(os.path.join(a.exp, "rows", f"{l}.json"))), cases, qrels) for l in labels}
    lines = []
    for subset, name in (("R", "Real logged queries"), ("P", "Constructed cross-project queries"), (None, "All")):
        lines.append(f"\n### {name}\n")
        lines += C.table_header(labels)
        for key, desc, kind in METRICS:
            vals = []
            for l in labels:
                xs = [m[key] for m in pq[l].values() if key in m and (subset is None or m["set"] == subset)]
                vals.append(statistics.fmean(xs) if xs else None)
            if all(v is None for v in vals):
                continue
            cells = []
            for i, (l, v) in enumerate(zip(labels, vals)):
                cell = C.fmt(v, kind)
                if i and v is not None and vals[i - 1] is not None and key not in ("ms",):
                    prev = labels[i - 1]
                    ids = [q for q in pq[l] if key in pq[l][q] and q in pq[prev] and key in pq[prev][q]
                           and (subset is None or pq[l][q]["set"] == subset)]
                    cell = C.delta_cell(cell, kind, C.boot([pq[prev][q][key] for q in ids],
                                                           [pq[l][q][key] for q in ids]))
                cells.append(cell)
            lines.append(f"| {desc} | " + " | ".join(cells) + " |")
        if subset is None:
            for l in labels:
                lines.append(C.latency_line(l, pq[l]))
    lines.append("\n(+x) = change from the previous column, mean of paired differences; * = 95% bootstrap "
                 "interval excludes 0. Relevance: pooled local-LLM grades (qrels.json); unjudged notes count as not relevant.")
    C.emit(lines, a.out)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--label", required=True)
    r.add_argument("--pkg", required=True)
    r.add_argument("--db", required=True)
    r.add_argument("--env", action="append")
    r.add_argument("--alts")
    j = sub.add_parser("judge")
    j.add_argument("--model", default=C.DEFAULT_JUDGE_MODEL)
    j.add_argument("--url", default=C.DEFAULT_JUDGE_URL)
    j.add_argument("--workers", type=int, default=4)
    j.add_argument("--db", default=os.path.join(EXP, "base.sqlite"))
    p = sub.add_parser("report")
    p.add_argument("--labels", required=True)
    p.add_argument("--out")
    for s in (r, j, p):
        s.add_argument("--exp", default=EXP)
    a = ap.parse_args()
    {"run": cmd_run, "judge": cmd_judge, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
