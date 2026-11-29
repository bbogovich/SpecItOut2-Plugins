#!/usr/bin/env python3
"""Project-work comparison: vault client versions (historical to experimental) and the sio-ref book client
answering the same realistic queries, graded by a local LLM.

    project_eval.py vault  --label L --pkg PKG --db DB [--env K=V …] [--exp DIR]
    project_eval.py ref    --label L --pkg PKG [--db ref.sqlite] [--exp DIR]
    project_eval.py judge  [--exp DIR] [--model M] [--url U] [--workers 4] [--vault-db DB] [--ref-db DB]
    project_eval.py report --labels A,B,… [--ref LABEL] [--exp DIR] [--out FILE]

Set: <exp>/sets/real.json — queries a local LLM wrote for an agent working in a real repository, from the
repository's README, files and commits only (never from vault notes), in six kinds: decision, debug,
toolchain, handoff, reference (book-type), cross. Project-work kinds are scoped `--project` as the
retrieval policy asks; a version without project scope runs them unscoped.

`vault` answers each query the way that version's CLI does — `context` shaped by `--brief` when the
version has it, the full result before — and records the answer's matches, linked notes, tokens and
latency. Any version from the first plugin (2026-11-15) and the pre-plugin client (2026-10-15) runs against
the same frozen index. `ref` answers with `sio-ref search` (top 3 sections) and costs the search plus
reading the top section. Grades: 0/1/2 per (query, note or section), pooled across every label, cached in
<exp>/qrels.json. Metrics are taken over what the agent sees, so every version is scored the same way.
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

EXP = os.path.expanduser("~/.specitout/exp-project")

VAULT_WORKER = r'''
import json, os, sys, time
pkg, db_path, cases_path, out_path, log_db = sys.argv[1:6]
sys.path.insert(0, pkg)
os.environ["VG_LOG_ENABLED"] = "0"; os.environ["VG_LOG_DB"] = log_db
from specitout.vault import query as Q
from specitout.vault.db import open_db
from specitout.config import load_config
cfg = load_config({"db": db_path}); cfg["db"] = db_path
db = open_db(db_path, readonly=True, create=False)
opts0 = {"exclude": cfg.get("exclude"), "dailyDir": cfg.get("dailyDir"), "_cfg": cfg}
emb = None
try:
    from specitout.vault.vectors import Embedder
    emb = Embedder(cfg); opts0["_embedder"] = emb
except Exception:
    pass
try:
    from specitout.vault.brief import brief_context
except Exception:
    brief_context = None
import inspect
has_project = "project" in inspect.getsource(Q)
Q.context(db, "warm up query", dict(opts0))
rows = []
for c in json.load(open(cases_path)):
    opts = dict(opts0)
    if c.get("project") and has_project:
        opts["project"] = c["project"]
    if c.get("keyword"):
        opts["keyword"] = c["keyword"]
    t0 = time.perf_counter()
    if c.get("command") == "search":
        rq = getattr(Q, "recency_question", None)
        fn = Q.recency_search if rq and rq(c["query"]) else Q.search
        res = fn(db, c["query"], opts)
        if hasattr(Q, "search_signal"):
            res = Q.search_signal(db, c["query"], opts, res)
    else:
        res = Q.context(db, c["query"], opts)
    ms = (time.perf_counter() - t0) * 1000
    if c.get("command") == "search":
        shaped = {k: v for k, v in res.items() if k != "_log"}
        matches = [m["path"] for m in res.get("results") or []]
        linked = []
    elif brief_context and "error" not in res:
        shaped = brief_context(res)
        matches = [m["path"] for m in shaped.get("matches") or []]
        linked = [m["path"] for m in shaped.get("linked") or []]
    else:
        shaped = {k: v for k, v in res.items() if k != "_log"}
        matches = [m["path"] for m in res.get("matches") or []]
        nodes = ((res.get("graph") or {}).get("nodes") or [])
        linked = [n["path"] for n in nodes if n.get("path") and n["path"] not in matches]
    shaped.pop("_log", None)
    text = json.dumps(shaped, ensure_ascii=False, default=lambda o: None)
    ret = shaped.get("retrieval") or {}
    rows.append({"id": c["id"], "matches": matches, "linked": linked, "tokens": round(len(text) / 3.6),
                 "ms": round(ms, 1), "weak": bool(ret.get("weak_match") or shaped.get("weak_match")),
                 "scoped": bool(opts.get("project")), "error": res.get("error")})
if emb:
    emb.close()
json.dump(rows, open(out_path, "w"))
'''


def load_cases(exp):
    return json.load(open(os.path.join(exp, "sets", "real.json")))


def _save_label(exp, label, info):
    p = os.path.join(exp, "rows", "labels.json")
    meta = json.load(open(p)) if os.path.exists(p) else {}
    meta[label] = {**info, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    json.dump(meta, open(p, "w"), indent=1)


def cmd_vault(a):
    cases = load_cases(a.exp)
    os.makedirs(os.path.join(a.exp, "rows"), exist_ok=True)
    tmp = os.path.join(a.exp, "rows", f".{a.label}.cases.json")
    json.dump(cases, open(tmp, "w"))
    out = os.path.join(a.exp, "rows", f"{a.label}.json")
    env = dict(os.environ)
    for kv in a.env or []:
        k, v = kv.split("=", 1)
        env[k] = v
    t0 = time.time()
    log_db = os.path.join(a.exp, "rows", ".throwaway-log.sqlite")
    subprocess.run([sys.executable, "-c", VAULT_WORKER, a.pkg, a.db, tmp, out, log_db], env=env, check=True)
    os.remove(tmp)
    _save_label(a.exp, a.label, {"kind": "vault", "pkg": a.pkg, "db": a.db, "env": a.env or [],
                                 "seconds": round(time.time() - t0, 1)})
    print(f"{a.label}: {len(cases)} queries in {time.time() - t0:.0f} s")


def cmd_ref(a):
    sys.path.insert(0, a.pkg)
    from specitout.ref import library as L
    db = L.open_db(a.db, readonly=True)
    rows = []
    for c in load_cases(a.exp):
        t0 = time.perf_counter()
        s = L.search(db, c["query"], limit=3)
        ms = (time.perf_counter() - t0) * 1000
        ids = [r["id"] for r in s.get("results") or []]
        cost = len(json.dumps(s, ensure_ascii=False)) / 3.6
        if ids:
            cost += L.read(db, ids[0])["tokens"] + 40
        rows.append({"id": c["id"], "matches": ["ref:" + i for i in ids], "linked": [], "tokens": round(cost),
                     "ms": round(ms, 1), "weak": s.get("match_mode") != "all terms", "mode": s.get("match_mode")})
    out = os.path.join(a.exp, "rows", f"{a.label}.json")
    json.dump(rows, open(out, "w"))
    _save_label(a.exp, a.label, {"kind": "ref", "pkg": a.pkg, "db": a.db})
    print(f"{a.label}: {len(rows)} queries")


# ── judging ──────────────────────────────────────────────────────────────────

JUDGE_SYSTEM = """You judge search results for a coding agent working in a developer's repository. The results
come from the developer's personal knowledge vault (notes) or from technical books (sections). Given what
the agent needed and a numbered list of results (title, summary or location, opening text), grade every one:
2 = it answers the need, or is exactly what the agent was looking for;
1 = partly relevant: the same specific subject and useful context, but not the answer;
0 = not relevant: a different subject, or only shares generic words or the same broad area.
Judge the specific need, not the general topic: a note about the same project but a different problem is 0.
Return only JSON: {"grades": [{"n": <number>, "g": <0|1|2>}, ...]} with one entry per result."""


def _cards(vault_db, ref_db, keys):
    import sqlite3
    cards = {}
    vk = [k for k in keys if not k.startswith("ref:")]
    rk = [k for k in keys if k.startswith("ref:")]
    if vk:
        con = sqlite3.connect(f"file:{vault_db}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        for p in vk:
            n = con.execute("SELECT title, type, project, summary FROM nodes WHERE path = ?", (p,)).fetchone()
            f = con.execute("SELECT body FROM node_fts WHERE path = ?", (p,)).fetchone()
            body = " ".join(((f["body"] if f else "") or "").split())[:700]
            cards[p] = (f"{n['title'] if n else p} (vault note {p}; type {(n['type'] if n else '') or '-'}; "
                        f"project {(n['project'] if n else '') or '-'})\n    summary: {(n['summary'] if n else '')[:240]}\n"
                        f"    opening: {body}")
        con.close()
    if rk:
        con = sqlite3.connect(f"file:{ref_db}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        for k in rk:
            key, _, o = k[4:].rpartition("/")
            r = con.execute("SELECT s.chain, s.text, b.title FROM sections s JOIN books b ON b.id = s.book_id"
                            " WHERE b.key = ? AND s.ord = ?", (key, int(o))).fetchone()
            cards[k] = (f"{r['title']}: {r['chain']} (book section)\n    opening: {' '.join(r['text'].split())[:700]}"
                        if r else f"{k} (missing)")
        con.close()
    return cards


def cmd_judge(a):
    cases = {c["id"]: c for c in load_cases(a.exp)}
    qp = os.path.join(a.exp, "qrels.json")
    qrels = json.load(open(qp)) if os.path.exists(qp) else {}
    pool: dict = {}
    for f in sorted(os.listdir(os.path.join(a.exp, "rows"))):
        if not f.endswith(".json") or f.startswith(".") or f == "labels.json":
            continue
        for r in json.load(open(os.path.join(a.exp, "rows", f))):
            s = pool.setdefault(r["id"], [])
            for p in r["matches"][:5] + r["linked"][:7]:
                if p not in s:
                    s.append(p)
    todo = [(q, [p for p in ps if p not in qrels.get(q, {})]) for q, ps in pool.items() if q in cases]
    todo = [(q, ps) for q, ps in todo if ps]
    print(f"{sum(len(ps) for _, ps in todo)} pairs to judge over {len(todo)} queries", flush=True)
    lock = threading.Lock()

    def work(item):
        qid, keys = item
        c = cases[qid]
        cards = _cards(a.vault_db, a.ref_db, keys)
        for i in range(0, len(keys), 12):
            chunk = keys[i:i + 12]
            scope = c.get("project") or c.get("keyword") or "none"
            lines = [f"Repository the agent works in: {c['project_ctx']}" if c.get("project_ctx")
                     else f"Search scope (project or keyword): {scope}", f"Query typed: {c['query']}",
                     f"What the agent needed: {c['questions'][0]}", "", "Results:"]
            lines += [f"[{n}] {cards[k]}" for n, k in enumerate(chunk, 1)]
            body = {"model": a.model, "temperature": 0, "max_tokens": 600, "reasoning_effort": "none",
                    "messages": [{"role": "system", "content": JUDGE_SYSTEM}, {"role": "user", "content": "\n".join(lines)}],
                    "response_format": {"type": "json_schema", "json_schema": {"name": "g", "strict": True, "schema": {
                        "type": "object", "required": ["grades"], "properties": {"grades": {"type": "array", "items": {
                            "type": "object", "required": ["n", "g"], "properties": {"n": {"type": "integer"},
                                                                                    "g": {"type": "integer"}}}}}}}}}
            for _ in range(3):
                try:
                    req = urllib.request.Request(a.url, data=json.dumps(body).encode(),
                                                 headers={"Content-Type": "application/json"})
                    with urllib.request.urlopen(req, timeout=600) as r:
                        txt = json.loads(r.read())["choices"][0]["message"]["content"]
                    grades = {g["n"]: max(0, min(2, int(g["g"])))
                              for g in json.loads(re.search(r"\{.*\}", txt, re.S).group(0))["grades"]}
                    with lock:
                        qq = qrels.setdefault(qid, {})
                        for n, k in enumerate(chunk, 1):
                            if n in grades:
                                qq[k] = grades[n]
                    break
                except Exception:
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


def per_query(rows, cases, qrels, vault_only_ideal=True):
    out = {}
    for r in rows:
        c = cases.get(r["id"])
        if not c:
            continue
        q = qrels.get(r["id"], {})
        g = lambda p: q.get(p) or 0
        answer = list(dict.fromkeys(r["matches"] + r["linked"]))
        top = r["matches"][:3]
        is_ref = bool(r["matches"]) and r["matches"][0].startswith("ref:")
        pool = [v for k, v in q.items() if k.startswith("ref:") == is_ref]
        ideal = sorted(pool, reverse=True)[:5]
        m = {"kind": c["kind"],
             "s1": int(bool(top) and g(top[0]) >= 1), "s1_strong": int(bool(top) and g(top[0]) >= 2),
             "s3": int(any(g(p) >= 1 for p in top)), "s3_strong": int(any(g(p) >= 2 for p in top)),
             "p3": (sum(g(p) >= 1 for p in top) / len(top)) if top else 0.0,
             "any_answer": int(any(g(p) >= 1 for p in answer)),
             "rel": sum(g(p) >= 1 for p in answer), "nonrel": sum(g(p) == 0 for p in answer),
             "ndcg5": (_dcg([g(p) for p in answer[:5]]) / _dcg(ideal)) if ideal and _dcg(ideal) > 0 else 0.0,
             "tokens": r["tokens"], "ms": r["ms"], "weak": int(r.get("weak", False)), "empty": int(not top)}
        out[r["id"]] = m
    return out


METRICS = [("s1", "top result relevant", "%"), ("s1_strong", "top result answers (grade 2)", "%"),
           ("s3", "relevant result in top 3", "%"), ("s3_strong", "answering result in top 3", "%"),
           ("p3", "precision of top 3", "%"), ("any_answer", "anything relevant in the answer", "%"),
           ("ndcg5", "nDCG@5 of the answer (graded)", "f"), ("rel", "relevant items per answer", "f"),
           ("nonrel", "not-relevant items per answer", "f"), ("weak", "flagged weak", "%"),
           ("tokens", "answer tokens (mean)", "i"), ("ms", "latency ms (mean, warm)", "i")]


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
    cases = {c["id"]: c for c in load_cases(a.exp)}
    qrels = json.load(open(os.path.join(a.exp, "qrels.json")))
    labels = a.labels.split(",")
    rows = {l: json.load(open(os.path.join(a.exp, "rows", f"{l}.json"))) for l in labels + ([a.ref] if a.ref else [])}
    pq = {l: per_query(rows[l], cases, qrels) for l in rows}
    base = a.baseline or labels[0]
    lines = []
    kinds = [None] + list(dict.fromkeys(c["kind"] for c in cases.values()))
    for kind in kinds:
        n = sum(1 for c in cases.values() if kind is None or c["kind"] == kind)
        lines.append(f"\n### {'All queries' if kind is None else kind} (n={n})\n")
        cols = list(rows)
        lines.append("| Metric | " + " | ".join(cols) + " |")
        lines.append("|---|" + "---|" * len(cols))
        mets = METRICS if kind is None else METRICS[:7] + METRICS[10:11]
        for key, desc, k in mets:
            cells = []
            for l in cols:
                ids = [q for q, m in pq[l].items() if kind is None or m["kind"] == kind]
                v = statistics.fmean(pq[l][q][key] for q in ids) if ids else None
                cell = _fmt(v, k)
                if l != base and key not in ("ms",) and l in labels:
                    both = [q for q in ids if q in pq[base]]
                    bt = _boot([pq[base][q][key] for q in both], [pq[l][q][key] for q in both])
                    if bt:
                        mul = 100 if k == "%" else 1
                        sig = "*" if bt[1] > 0 or bt[2] < 0 else ""
                        cell += f" ({bt[0] * mul:+.1f}{sig})" if k in ("%", "i") else f" ({bt[0]:+.3f}{sig})"
                cells.append(cell)
            lines.append(f"| {desc} | " + " | ".join(cells) + " |")
    for l in rows:
        xs = sorted(m["ms"] for m in pq[l].values())
        lines.append(f"\n{l}: latency p50 {xs[len(xs) // 2]:.0f} ms, p95 {xs[int(.95 * len(xs))]:.0f} ms, n={len(xs)}")
    lines.append(f"\n(+x) = change from {base}, mean of paired differences; * = 95% bootstrap interval excludes 0. "
                 "Relevance: pooled local-LLM grades; unjudged items count as not relevant.")
    text = "\n".join(lines)
    print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("vault")
    v.add_argument("--label", required=True)
    v.add_argument("--pkg", required=True)
    v.add_argument("--db", required=True)
    v.add_argument("--env", action="append")
    r = sub.add_parser("ref")
    r.add_argument("--label", required=True)
    r.add_argument("--pkg", required=True)
    r.add_argument("--db", default=os.path.expanduser("~/.specitout/ref.sqlite"))
    j = sub.add_parser("judge")
    j.add_argument("--model", default="google/gemma-4-31b-qat")
    j.add_argument("--url", default="http://127.0.0.1:1235/v1/chat/completions")
    j.add_argument("--workers", type=int, default=4)
    j.add_argument("--vault-db", default=os.path.expanduser("~/.specitout/exp/base.sqlite"))
    j.add_argument("--ref-db", default=os.path.expanduser("~/.specitout/ref.sqlite"))
    p = sub.add_parser("report")
    p.add_argument("--labels", required=True)
    p.add_argument("--ref")
    p.add_argument("--baseline")
    p.add_argument("--out")
    for s in (v, r, j, p):
        s.add_argument("--exp", default=EXP)
    a = ap.parse_args()
    {"vault": cmd_vault, "ref": cmd_ref, "judge": cmd_judge, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
