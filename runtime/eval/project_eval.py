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
import json
import os
import statistics
import sys
import time

import eval_common as C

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


def cmd_vault(a):
    cases = load_cases(a.exp)
    log_db = os.path.join(a.exp, "rows", ".throwaway-log.sqlite")
    out, t0 = C.run_cases(a.exp, a.label, cases, VAULT_WORKER, a.pkg, a.db, a.env, extra=(log_db,))
    C.save_label(a.exp, a.label, {"kind": "vault", "pkg": a.pkg, "db": a.db, "env": a.env or [],
                                  "seconds": round(time.time() - t0, 1), "ts": C.now()})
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
    C.save_label(a.exp, a.label, {"kind": "ref", "pkg": a.pkg, "db": a.db, "ts": C.now()})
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
    cards = {}
    vk = [k for k in keys if not k.startswith("ref:")]
    rk = [k for k in keys if k.startswith("ref:")]
    if vk:
        con = C.open_ro(vault_db)
        for p in vk:
            n = C.note_fields(con, p)
            cards[p] = (f"{n['title']} (vault note {p}; type {n['type'] or '-'}; project {n['project'] or '-'})\n"
                        f"    summary: {n['summary']}\n    opening: {n['body']}")
        con.close()
    if rk:
        con = C.open_ro(ref_db)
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
    qp, qrels = C.load_qrels(a.exp)
    pool = C.pool_rows(a.exp, lambda r: r["matches"][:5] + r["linked"][:7])

    def prepare(qid, keys):
        c = cases[qid]
        cards = _cards(a.vault_db, a.ref_db, keys)
        scope = c.get("project") or c.get("keyword") or "none"

        def user_of(chunk):
            lines = [f"Repository the agent works in: {c['project_ctx']}" if c.get("project_ctx")
                     else f"Search scope (project or keyword): {scope}", f"Query typed: {c['query']}",
                     f"What the agent needed: {c['questions'][0]}", "", "Results:"]
            lines += [f"[{n}] {cards[k]}" for n, k in enumerate(chunk, 1)]
            return "\n".join(lines)
        return user_of

    C.judge_loop(pool, cases, qrels, qp, a, JUDGE_SYSTEM, prepare)


# ── metrics ──────────────────────────────────────────────────────────────────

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
             "ndcg5": (C.dcg([g(p) for p in answer[:5]]) / C.dcg(ideal)) if ideal and C.dcg(ideal) > 0 else 0.0,
             "tokens": r["tokens"], "ms": r["ms"], "weak": int(r.get("weak", False)), "empty": int(not top)}
        out[r["id"]] = m
    return out


METRICS = [("s1", "top result relevant", "%"), ("s1_strong", "top result answers (grade 2)", "%"),
           ("s3", "relevant result in top 3", "%"), ("s3_strong", "answering result in top 3", "%"),
           ("p3", "precision of top 3", "%"), ("any_answer", "anything relevant in the answer", "%"),
           ("ndcg5", "nDCG@5 of the answer (graded)", "f"), ("rel", "relevant items per answer", "f"),
           ("nonrel", "not-relevant items per answer", "f"), ("weak", "flagged weak", "%"),
           ("tokens", "answer tokens (mean)", "i"), ("ms", "latency ms (mean, warm)", "i")]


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
        lines += C.table_header(cols)
        mets = METRICS if kind is None else METRICS[:7] + METRICS[10:11]
        for key, desc, k in mets:
            cells = []
            for l in cols:
                ids = [q for q, m in pq[l].items() if kind is None or m["kind"] == kind]
                v = statistics.fmean(pq[l][q][key] for q in ids) if ids else None
                cell = C.fmt(v, k)
                if l != base and key not in ("ms",) and l in labels:
                    both = [q for q in ids if q in pq[base]]
                    cell = C.delta_cell(cell, k, C.boot([pq[base][q][key] for q in both],
                                                       [pq[l][q][key] for q in both]))
                cells.append(cell)
            lines.append(f"| {desc} | " + " | ".join(cells) + " |")
    for l in rows:
        lines.append(C.latency_line(l, pq[l]))
    lines.append(f"\n(+x) = change from {base}, mean of paired differences; * = 95% bootstrap interval excludes 0. "
                 "Relevance: pooled local-LLM grades; unjudged items count as not relevant.")
    C.emit(lines, a.out)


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
    j.add_argument("--model", default=C.DEFAULT_JUDGE_MODEL)
    j.add_argument("--url", default=C.DEFAULT_JUDGE_URL)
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
