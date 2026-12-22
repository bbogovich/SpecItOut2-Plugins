#!/usr/bin/env python3
"""Measure vault retrieval and capture with and without vectors (R-VAULT-028).

    run_eval.py retrieval --data <dir> --method NAME:PKG:DB[:off] [--method …] [--cold 20]
    run_eval.py capture   --data <dir> --pkg PKG --db DB [--baseline-pkg PKG --baseline-db DB]
    run_eval.py replay    <set> [--out FILE] [--compare EARLIER] [--pkg PKG] [--config C --vault V --db DB]

A method is a label, the Python package root to import (`<root>/specitout`), the index database, and
`off` to run with the embedder disabled. Each method runs in its own subprocess, so two versions of
the package never share an interpreter. Queries are not logged (VG_LOG_ENABLED=0).

`replay` (R-VAULT-030.C8, #34) re-runs each query of a baseline set (make_baseline.py) through the CLI with its
recorded command and options, as actor `agent:compare`, and reports top-1 useful and recall@3 over the `useful`
queries and the weak flag's precision and recall with `absent` as the positive label.

Retrieval metrics per query kind: hit@1, hit@5 and MRR@10 of the target among the seeds (10 seeds),
"in answer" (target anywhere in a default `context` call: 3 seeds + graph), warm in-process latency,
and for absent queries the signals a caller gets (match mode, weak-match flag, best similarity).
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import time

WORKER = r'''
import json, os, sys, time
pkg, db_path, data, cold = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
sys.path.insert(0, pkg)
os.environ["VG_LOG_ENABLED"] = "0"
from specitout.vault import query as Q
from specitout.vault.db import open_db
from specitout.config import load_config
if db_path == "postgres":
    cfg = load_config({})
    cfg["store"]["kind"] = "postgres"
    if os.environ.get("VG_PG_EXACT"):
        cfg["store"]["vectorIndex"] = "exact"
else:
    cfg = load_config({"db": db_path})
    cfg["db"] = db_path
try:
    from specitout.vault.db import configure_store
    configure_store(cfg)
except ImportError:
    pass
db = open_db(cfg["db"], readonly=True, create=False)
opts = {"exclude": cfg["exclude"], "dailyDir": cfg["dailyDir"], "_cfg": cfg}
emb = None
if hasattr(Q, "_hybrid_seeds"):
    from specitout.vault.vectors import Embedder
    emb = Embedder(cfg)
    opts["_embedder"] = emb
cases = json.load(open(data))
out = []
for c in cases:
    t0 = time.perf_counter()
    if hasattr(Q, "_hybrid_seeds"):
        seeds, info = Q._hybrid_seeds(db, c["query"], {**opts, **({"also": c["alts"]} if c.get("alts") else {})}, 10)
    else:
        seeds, info = Q.search(db, c["query"], {**opts, "limit": 10}), None
    t1 = time.perf_counter()
    ctx = Q.context(db, c["query"], {**opts, **({"also": c["alts"]} if c.get("alts") else {})})
    t2 = time.perf_counter()
    paths = [r["path"] for r in seeds.get("results", [])]
    answer = [m["path"] for m in ctx.get("matches", [])] + [n["path"] for n in (ctx.get("graph") or {}).get("nodes") or []]
    tokens = len(json.dumps({k: v for k, v in ctx.items() if not k.startswith("_")}, default=str)) // 4
    out.append({"kind": c["kind"], "query": c["query"], "target": c.get("target"),
                "rank": (paths.index(c["target"]) + 1) if c.get("target") in paths else None,
                "in_answer": c.get("target") in answer if c.get("target") else None,
                "top": paths[:3], "match_mode": seeds.get("match_mode"),
                "weak": bool(info and info.get("weak_match")), "best_sim": (info or {}).get("best_similarity"),
                "mode": (info or {}).get("mode", "full-text"), "seed_ms": (t1 - t0) * 1000,
                "context_ms": (t2 - t1) * 1000, "answer_tokens": tokens,
                "section": next((r.get("section") for r in seeds.get("results", []) if r["path"] == c.get("target")), None)})
if emb: emb.close()
db.close()
json.dump(out, sys.stdout, default=str)
'''


def run_method(pkg, db, data, off, cold, exact=False):
    env = {**os.environ, "VG_LOG_ENABLED": "0"}
    if exact:
        env["VG_PG_EXACT"] = "1"
    if off:
        env["VG_EMBEDDER"] = "off"
    r = subprocess.run([sys.executable, "-c", WORKER, pkg, db, data, str(cold)], capture_output=True, text=True, env=env)
    if r.returncode:
        sys.exit(f"worker failed for {pkg}: {r.stderr[-2000:]}")
    return json.loads(r.stdout)


def cold_cli(pkg, db, queries, off):
    """Whole `vg context` processes, as agents run them: interpreter start, embedder start, query."""
    env = {**os.environ, "VG_LOG_ENABLED": "0", "PYTHONPATH": pkg}
    if off:
        env["VG_EMBEDDER"] = "off"
    target = [] if db == "postgres" else ["--db", db]
    if db == "postgres":
        env["VG_STORE"] = "postgres"
    times = []
    for q in queries:
        t0 = time.perf_counter()
        subprocess.run([sys.executable, "-m", "specitout.vault", "context", q, *target], capture_output=True, env=env)
        times.append((time.perf_counter() - t0) * 1000)
    return times


def summarise(rows):
    kinds = sorted({r["kind"] for r in rows}, key=["exact", "terms", "question", "partial", "absent"].index)
    out = {}
    for k in kinds + ["all-present"]:
        rs = [r for r in rows if (r["kind"] == k if k != "all-present" else r["kind"] != "absent")]
        if not rs:
            continue
        s = {"n": len(rs), "seed_ms_median": round(statistics.median(r["seed_ms"] for r in rs), 1),
             "context_ms_median": round(statistics.median(r["context_ms"] for r in rs), 1),
             "answer_tokens_median": int(statistics.median(r["answer_tokens"] for r in rs))}
        if k != "absent":
            s.update({"hit1": sum(1 for r in rs if r["rank"] == 1), "hit5": sum(1 for r in rs if r["rank"] and r["rank"] <= 5),
                      "mrr10": round(sum(1 / r["rank"] for r in rs if r["rank"]) / len(rs), 3),
                      "in_answer": sum(1 for r in rs if r["in_answer"]),
                      "weak_flagged": sum(1 for r in rs if r["weak"]),
                      "any_term": sum(1 for r in rs if r["match_mode"] == "any term")})
        else:
            s.update({"weak_flagged": sum(1 for r in rs if r["weak"]),
                      "any_term": sum(1 for r in rs if r["match_mode"] == "any term"),
                      "returned_something": sum(1 for r in rs if r["top"])})
        sims = [r["best_sim"] for r in rs if r["best_sim"] is not None]
        if sims:
            s["best_sim_median"] = round(statistics.median(sims), 3)
        out[k] = s
    return out


def main():
    ap = argparse.ArgumentParser()
    if (sys.argv[1:2] or [""])[0] == "replay":
        sys.exit(replay_main(sys.argv[2:]))
    ap.add_argument("what", choices=["retrieval", "capture", "replay"])
    ap.add_argument("--data", default=os.path.expanduser("~/.specitout/eval"))
    ap.add_argument("--method", action="append", default=[])
    ap.add_argument("--cold", type=int, default=15)
    ap.add_argument("--pkg")
    ap.add_argument("--db")
    ap.add_argument("--baseline-pkg")
    ap.add_argument("--baseline-db")
    a = ap.parse_args()
    if a.what == "retrieval":
        data = os.path.join(a.data, "retrieval.json")
        report = {}
        for m in a.method:
            label, pkg, db, *rest = m.split(":")
            off, exact = "off" in rest, "exact" in rest
            rows = run_method(pkg, db, data, off, a.cold, exact)
            json.dump(rows, open(os.path.join(a.data, f"rows-{label}.json"), "w"), indent=1)
            qs = [r["query"] for r in rows][: a.cold]
            cold = cold_cli(pkg, db, qs, off) if a.cold else []
            report[label] = {"by_kind": summarise(rows),
                             "cold_cli_ms_median": round(statistics.median(cold), 1) if cold else None}
            print(f"{label}: done", file=sys.stderr)
        json.dump(report, open(os.path.join(a.data, "report-retrieval.json"), "w"), indent=1)
        print(json.dumps(report, indent=1))
    else:
        capture_eval(a)


CAPTURE_WORKER = r'''
import json, os, sys, time
pkg, db_path, data, off = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] == "1"
sys.path.insert(0, pkg)
os.environ["VG_LOG_ENABLED"] = "0"
from specitout.config import load_config
from specitout.vault import query as Q
from specitout.vault.db import open_db
if db_path == "postgres":
    cfg = load_config({}); cfg["store"]["kind"] = "postgres"
else:
    cfg = load_config({"db": db_path}); cfg["db"] = db_path
from specitout.vault.db import configure_store
configure_store(cfg)
db = open_db(cfg["db"], readonly=True, create=False)
have_vec = False
try:
    from specitout.vault.vectors import similar_to_draft, Embedder
    emb = None if off else Embedder(cfg)
    have_vec = emb is not None and emb.available
except ImportError:
    emb = None
out = []
for c in json.load(open(data)):
    contents = f"---\ntitle: {json.dumps(c['title'])}\n---\n\n# {c['title']}\n\n{c['body']}\n"
    t0 = time.perf_counter()
    s = Q.search(db, c["title"], {"exclude": cfg["exclude"], "dailyDir": cfg["dailyDir"], "limit": 3})
    t1 = time.perf_counter()
    rec = {"kind": c["kind"], "source": c.get("source"), "search_top3": [r["path"] for r in s.get("results", [])],
           "search_ms": (t1 - t0) * 1000}
    if have_vec:
        hits, reason = similar_to_draft(cfg, contents, embedder=emb, k=5)
        t2 = time.perf_counter()
        rec.update({"vec_top": hits, "vec_ms": (t2 - t1) * 1000})
    out.append(rec)
if emb: emb.close()
json.dump(out, sys.stdout, default=str)
'''


def capture_eval(a):
    data = os.path.join(a.data, "capture.json")
    res = {}
    for label, pkg, db, off in (("baseline", a.baseline_pkg, a.baseline_db, True), ("new", a.pkg, a.db, False)):
        if not pkg:
            continue
        env = {**os.environ, "VG_LOG_ENABLED": "0", **({"VG_EMBEDDER": "off"} if off else {})}
        r = subprocess.run([sys.executable, "-c", CAPTURE_WORKER, pkg, db, data, "1" if off else "0"],
                           capture_output=True, text=True, env=env)
        if r.returncode:
            sys.exit(r.stderr[-2000:])
        res[label] = json.loads(r.stdout)
    json.dump(res, open(os.path.join(a.data, "rows-capture.json"), "w"), indent=1)
    report = {}
    for label, rows in res.items():
        for kind in ("restated", "extended", "new"):
            rs = [r for r in rows if r["kind"] == kind]
            if not rs:
                continue
            s = {"n": len(rs), "title_search_finds_source_top3": sum(1 for r in rs if r["source"] and r["source"] in r["search_top3"])
                 if kind != "new" else None, "search_ms_median": round(statistics.median(r["search_ms"] for r in rs), 1)}
            if "vec_top" in rs[0]:
                top = [(r["vec_top"] or [{}])[0] for r in rs]
                src_sim = [next((h["similarity"] for h in (r["vec_top"] or []) if h["path"] == r["source"]), None) for r in rs]
                s.update({
                    "nearest_is_source": sum(1 for r, t in zip(rs, top) if r["source"] and t.get("path") == r["source"]) if kind != "new" else None,
                    "source_in_top5": sum(1 for x in src_sim if x is not None) if kind != "new" else None,
                    "source_sim_median": round(statistics.median([x for x in src_sim if x is not None]), 3) if any(x is not None for x in src_sim) else None,
                    "refused_at_0.95": sum(1 for t in top if t.get("similarity", 0) >= 0.95),
                    "flagged_at_0.85": sum(1 for t in top if t.get("similarity", 0) >= 0.85),
                    "top_sim_median": round(statistics.median(t.get("similarity", 0) for t in top), 3),
                    "top_sim_max": round(max(t.get("similarity", 0) for t in top), 3),
                    "vec_ms_median": round(statistics.median(r["vec_ms"] for r in rs), 1)})
            report[f"{label}:{kind}"] = s
    json.dump(report, open(os.path.join(a.data, "report-capture.json"), "w"), indent=1)
    print(json.dumps(report, indent=1))


# ── replay (R-VAULT-030.C8) ──────────────────────────────────────────────────────────────────────
REPLAY_ACTOR = "agent:compare"
RUNTIME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
# Logged arguments that are the query text or positional arguments, not flags.
_POSITIONAL = {"search": ("term",), "context": ("question",), "neighborhood": ("seeds",),
               "route": ("from", "to"), "path": ("from", "to", "maxHops")}
FIGURES = ("useful_queries", "absent_queries", "errors", "top1_useful", "top1_useful_count", "recall_at_3",
           "weak_flagged", "weak_precision", "weak_recall")


def _kebab(key: str) -> str:
    return "".join("-" + c.lower() if c.isupper() else c for c in key)


def replay_argv(row: dict) -> list:
    """The CLI call that ran the logged query: command, positional text, then each recorded option."""
    cmd, args = row["command"], dict(row.get("args") or {})
    if cmd == "search":
        argv = [cmd, str(args.get("term") or row.get("query") or "")]
    elif cmd == "context":
        argv = [cmd, str(args.get("question") or row.get("query") or "")]
    elif cmd == "neighborhood":
        seeds = args.get("seeds")
        argv = [cmd, *(seeds if isinstance(seeds, list) else str(row.get("query") or "").split())]
    elif cmd in ("route", "path"):
        argv = [cmd, str(args.get("from") or ""), str(args.get("to") or "")]
        if cmd == "path" and args.get("maxHops") is not None:
            argv.append(f"--depth={args['maxHops']}")
    else:
        raise ValueError(f"cannot replay command {cmd!r}")
    for key, value in args.items():
        if key in _POSITIONAL.get(cmd, ()) or key == "via" or value is None or value == "":
            continue
        if key == "keywordExpand":
            if value is False:
                argv.append("--keyword-expand=off")
            continue
        if value is False:
            continue
        flag = "--" + _kebab(key)
        for v in (value if isinstance(value, list) else [value]):
            argv.append(flag if v is True else f"{flag}={v}")
    return argv


def returned_paths(result: dict) -> list:
    """Notes in the order the query log ranks them: matches (or results), then graph nodes not among them."""
    matches = result.get("matches") if "matches" in result else result.get("results") or []
    nodes = ((result.get("graph") or {}).get("nodes") or result.get("nodes") or result.get("linked") or [])
    paths = [m["path"] for m in matches or [] if isinstance(m, dict) and m.get("path")]
    for n in nodes:
        if isinstance(n, dict) and n.get("path") and n["path"] not in paths:
            paths.append(n["path"])
    return paths


def replay_rows(rows: list, pkg: str, target: list) -> list:
    env = {**os.environ, "VG_LOG_ENABLED": "0", "SPECITOUT_ACTOR": REPLAY_ACTOR, "PYTHONPATH": pkg}
    env.pop("VG_BRIEF", None)
    out = []
    for row in rows:
        rec = {"queryId": row["queryId"], "label": row["label"], "command": row["command"], "query": row["query"]}
        try:
            argv = replay_argv(row)
        except ValueError as err:
            out.append({**rec, "error": str(err), "top3": [], "weak": False})
            continue
        p = subprocess.run([sys.executable, "-m", "specitout.vault", *argv, *target], capture_output=True,
                           text=True, env=env)
        try:
            result = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {}
        except ValueError:
            result = {"error": "unparseable output"}
        paths = returned_paths(result) if isinstance(result, dict) else []
        weak = bool(isinstance(result, dict) and (result.get("weak_match")
                                                   or (result.get("retrieval") or {}).get("weak_match")))
        rec.update({"top3": paths[:3], "returned": len(paths), "weak": weak})
        if isinstance(result, dict) and result.get("error"):
            rec["error"] = str(result["error"])
        if row["label"] == "useful":
            useful = set(row.get("useful") or [])
            rec["useful"] = sorted(useful)
            rec["top1_useful"] = bool(paths) and paths[0] in useful
            rec["recall_at_3"] = round(len(useful & set(paths[:3])) / len(useful), 3) if useful else 0.0
        out.append(rec)
    return out


def replay_figures(rows: list) -> dict:
    useful = [r for r in rows if r["label"] == "useful"]
    absent = [r for r in rows if r["label"] == "absent"]
    tp = sum(1 for r in absent if r["weak"])
    fp = sum(1 for r in useful if r["weak"])
    top1 = sum(1 for r in useful if r.get("top1_useful"))
    return {"useful_queries": len(useful), "absent_queries": len(absent),
            "errors": sum(1 for r in rows if r.get("error")),
            "top1_useful": round(top1 / len(useful), 3) if useful else None, "top1_useful_count": top1,
            "recall_at_3": round(sum(r.get("recall_at_3", 0) for r in useful) / len(useful), 3) if useful else None,
            "weak_flagged": tp + fp,
            "weak_precision": round(tp / (tp + fp), 3) if tp + fp else None,
            "weak_recall": round(tp / len(absent), 3) if absent else None}


def replay_compare(report: dict, earlier: dict, earlier_path: str) -> dict:
    changes = {}
    for key in FIGURES:
        before, after = (earlier.get("figures") or {}).get(key), report["figures"].get(key)
        change = round(after - before, 3) if isinstance(after, (int, float)) and isinstance(before, (int, float)) else None
        changes[key] = {"before": before, "after": after, "change": change}
    prev = {r["queryId"]: r for r in earlier.get("rows") or []}
    moved = [{"queryId": r["queryId"], "query": r["query"],
              "before": {k: prev[r["queryId"]].get(k) for k in ("top1_useful", "recall_at_3", "weak")},
              "after": {k: r.get(k) for k in ("top1_useful", "recall_at_3", "weak")}}
             for r in report["rows"] if r["queryId"] in prev
             and any(prev[r["queryId"]].get(k) != r.get(k) for k in ("top1_useful", "recall_at_3", "weak"))]
    return {"earlier": earlier_path, "changes": changes, "queries_changed": moved}


def replay_main(argv) -> int:
    ap = argparse.ArgumentParser(prog="run_eval.py replay")
    ap.add_argument("set")
    ap.add_argument("--out")
    ap.add_argument("--compare")
    ap.add_argument("--pkg", default=RUNTIME, help="package root to run (<root>/specitout); default this checkout")
    for flag in ("config", "vault", "db"):
        ap.add_argument(f"--{flag}")
    a = ap.parse_args(argv)
    rows = [json.loads(line) for line in open(a.set, encoding="utf-8") if line.strip()]
    target = [x for flag in ("config", "vault", "db") if getattr(a, flag) for x in (f"--{flag}", getattr(a, flag))]
    t0 = time.time()
    replayed = replay_rows(rows, os.path.abspath(a.pkg), target)
    report = {"set": os.path.abspath(a.set), "ran": time.strftime("%Y-%m-%dT%H:%M:%S"), "actor": REPLAY_ACTOR,
              "pkg": os.path.abspath(a.pkg), "seconds": round(time.time() - t0, 1),
              "figures": replay_figures(replayed),
              "definitions": {"top1_useful": "share of useful queries whose first returned note is one reported useful",
                              "recall_at_3": "mean over useful queries of the share of its useful notes among the first three returned",
                              "weak_precision": "absent queries flagged weak / all queries flagged weak",
                              "weak_recall": "absent queries flagged weak / absent queries"},
              "rows": replayed}
    if a.compare:
        report["compare"] = replay_compare(report, json.load(open(a.compare, encoding="utf-8")), a.compare)
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.set)),
                                f"replay-{os.path.splitext(os.path.basename(a.set))[0]}-{time.strftime('%Y%m%dT%H%M%S')}.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1, ensure_ascii=False)
    summary = {"written": out, "figures": report["figures"]}
    if a.compare:
        summary["changes"] = {k: v["change"] for k, v in report["compare"]["changes"].items()}
        summary["queries_changed"] = len(report["compare"]["queries_changed"])
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    main()
