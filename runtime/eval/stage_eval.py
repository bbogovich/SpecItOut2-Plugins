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
import concurrent.futures as cf
import json
import os
import random
import re
import statistics
import subprocess
import sys
import threading
import time
import urllib.request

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
    os.makedirs(os.path.join(a.exp, "rows"), exist_ok=True)
    tmp = os.path.join(a.exp, "rows", f".{a.label}.cases.json")
    json.dump(cases, open(tmp, "w"))
    out = os.path.join(a.exp, "rows", f"{a.label}.json")
    env = dict(os.environ)
    for kv in a.env or []:
        k, v = kv.split("=", 1)
        env[k] = v
    t0 = time.time()
    subprocess.run([sys.executable, "-c", WORKER, a.pkg, a.db, tmp, out], env=env, check=True)
    os.remove(tmp)
    meta_p = os.path.join(a.exp, "rows", "labels.json")
    meta = json.load(open(meta_p)) if os.path.exists(meta_p) else {}
    meta[a.label] = {"pkg": a.pkg, "db": a.db, "env": a.env or [], "alts": a.alts,
                     "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "seconds": round(time.time() - t0, 1)}
    json.dump(meta, open(meta_p, "w"), indent=1)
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
    import sqlite3
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    cards = {}
    for p in paths:
        n = con.execute("SELECT title, type, project, summary FROM nodes WHERE path = ?", (p,)).fetchone()
        f = con.execute("SELECT body FROM node_fts WHERE path = ?", (p,)).fetchone()
        body = " ".join(((f["body"] if f else "") or "").split())[:700]
        cards[p] = {"title": n["title"] if n else p, "type": n["type"] if n else "",
                    "project": n["project"] if n else "", "summary": (n["summary"] if n else "")[:240],
                    "body": body}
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
    qp = os.path.join(a.exp, "qrels.json")
    qrels = json.load(open(qp)) if os.path.exists(qp) else {}
    pool: dict = {}
    for f in sorted(os.listdir(os.path.join(a.exp, "rows"))):
        if not f.endswith(".json") or f.startswith(".") or f == "labels.json":
            continue
        for r in json.load(open(os.path.join(a.exp, "rows", f))):
            s = pool.setdefault(r["id"], [])
            for p in r["matches"][:5] + r["linked"] + r["seeds"][:5]:
                if p not in s:
                    s.append(p)
    for qid, c in cases.items():          # feedback-useful notes and constructed targets are judged too
        s = pool.setdefault(qid, [])
        for p in c.get("useful", []) + ([c["target"]] if c.get("target") else []):
            if p not in s:
                s.append(p)
    todo = [(qid, [p for p in ps if p not in qrels.get(qid, {})]) for qid, ps in pool.items() if qid in cases]
    todo = [(q, ps) for q, ps in todo if ps]
    print(f"{sum(len(ps) for _, ps in todo)} pairs to judge over {len(todo)} queries", flush=True)
    lock = threading.Lock()

    def work(item):
        qid, paths = item
        c = cases[qid]
        cards = _note_cards(a.db, paths)
        for i in range(0, len(paths), 12):
            chunk = paths[i:i + 12]
            scope = c.get("project") or c.get("keyword") or "none"
            lines = [f"Query typed: {c['query']}", f"Search scope (project or keyword): {scope}",
                     f"What the searcher needed: {_need(c)}", "", "Notes:"]
            for n, p in enumerate(chunk, 1):
                k = cards[p]
                lines.append(f"[{n}] {k['title']} (path {p}; type {k['type'] or '-'}; project {k['project'] or '-'})\n"
                             f"    summary: {k['summary']}\n    opening: {k['body']}")
            body = {"model": a.model, "temperature": 0, "max_tokens": 600, "reasoning_effort": "none",
                    "messages": [{"role": "system", "content": JUDGE_SYSTEM}, {"role": "user", "content": "\n".join(lines)}],
                    "response_format": {"type": "json_schema", "json_schema": {"name": "g", "strict": True, "schema": {
                        "type": "object", "required": ["grades"], "properties": {"grades": {"type": "array", "items": {
                            "type": "object", "required": ["n", "g"], "properties": {"n": {"type": "integer"},
                                                                                    "g": {"type": "integer"}}}}}}}}}
            for attempt in range(3):
                try:
                    req = urllib.request.Request(a.url, data=json.dumps(body).encode(),
                                                 headers={"Content-Type": "application/json"})
                    with urllib.request.urlopen(req, timeout=600) as r:
                        txt = json.loads(r.read())["choices"][0]["message"]["content"]
                    grades = {g["n"]: max(0, min(2, int(g["g"]))) for g in json.loads(re.search(r"\{.*\}", txt, re.S).group(0))["grades"]}
                    with lock:
                        qq = qrels.setdefault(qid, {})
                        for n, p in enumerate(chunk, 1):
                            if n in grades:
                                qq[p] = grades[n]
                    break
                except Exception as err:
                    time.sleep(3)
        with lock:
            json.dump(qrels, open(qp, "w"))

    with cf.ThreadPoolExecutor(max_workers=a.workers) as ex:
        for i, _ in enumerate(ex.map(work, todo), 1):
            if i % 20 == 0:
                print(f"  {i}/{len(todo)} queries judged", flush=True)
    json.dump(qrels, open(qp, "w"))
    print(f"qrels: {sum(len(v) for v in qrels.values())} grades over {len(qrels)} queries")


# ── metrics ──────────────────────────────────────────────────────────────────

def _dcg(gs):
    import math
    return sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(gs))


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
            "ndcg5": (_dcg(seeds5) / _dcg(ideal)) if ideal and _dcg(ideal) > 0 else 0.0,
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


def _fmt(v, kind):
    if v is None:
        return "—"
    return f"{100 * v:.1f}" if kind == "%" else (f"{v:.0f}" if kind == "i" else f"{v:.3f}")


def _boot(a, b, n=4000):
    random.seed(7)
    d = [y - x for x, y in zip(a, b)]
    if not d:
        return None
    ms = sorted(statistics.fmean(random.choices(d, k=len(d))) for _ in range(n))
    return statistics.fmean(d), ms[int(0.025 * n)], ms[int(0.975 * n)]


def cmd_report(a):
    cases = {c["id"]: c for c in load_sets(a.exp)}
    qrels = json.load(open(os.path.join(a.exp, "qrels.json")))
    labels = a.labels.split(",")
    pq = {l: per_query(json.load(open(os.path.join(a.exp, "rows", f"{l}.json"))), cases, qrels) for l in labels}
    lines = []
    for subset, name in (("R", "Real logged queries"), ("P", "Constructed cross-project queries"), (None, "All")):
        lines.append(f"\n### {name}\n")
        lines.append("| Metric | " + " | ".join(labels) + " |")
        lines.append("|---|" + "---|" * len(labels))
        for key, desc, kind in METRICS:
            vals = []
            for l in labels:
                xs = [m[key] for m in pq[l].values() if key in m and (subset is None or m["set"] == subset)]
                vals.append(statistics.fmean(xs) if xs else None)
            if all(v is None for v in vals):
                continue
            cells = []
            for i, (l, v) in enumerate(zip(labels, vals)):
                cell = _fmt(v, kind)
                if i and v is not None and vals[i - 1] is not None and key not in ("ms",):
                    prev = labels[i - 1]
                    ids = [q for q in pq[l] if key in pq[l][q] and q in pq[prev] and key in pq[prev][q]
                           and (subset is None or pq[l][q]["set"] == subset)]
                    bt = _boot([pq[prev][q][key] for q in ids], [pq[l][q][key] for q in ids])
                    if bt:
                        mul = 100 if kind == "%" else 1
                        sig = "*" if bt[1] > 0 or bt[2] < 0 else ""
                        cell += f" ({bt[0] * mul:+.1f}{sig})" if kind in ("%", "i") else f" ({bt[0]:+.3f}{sig})"
                cells.append(cell)
            lines.append(f"| {desc} | " + " | ".join(cells) + " |")
        if subset is None:
            for l in labels:
                xs = sorted(m["ms"] for m in pq[l].values())
                lines.append(f"\n{l}: latency p50 {xs[len(xs)//2]:.0f} ms, p95 {xs[int(.95*len(xs))]:.0f} ms, "
                             f"n={len(xs)}")
    lines.append("\n(+x) = change from the previous column, mean of paired differences; * = 95% bootstrap "
                 "interval excludes 0. Relevance: pooled local-LLM grades (qrels.json); unjudged notes count as not relevant.")
    text = "\n".join(lines)
    print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")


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
    j.add_argument("--model", default="google/gemma-4-31b-qat")
    j.add_argument("--url", default="http://127.0.0.1:1235/v1/chat/completions")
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
