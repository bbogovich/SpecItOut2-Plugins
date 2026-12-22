#!/usr/bin/env python3
"""Freeze a labelled baseline set from the query log (R-VAULT-030.C7, #34).

    make_baseline.py [--days N] [--out FILE] [--eval-dir DIR]

Every query of the last N days (default 7) whose latest feedback names a useful note (label `useful`,
with those notes) or reports it `--absent` (label `absent`) becomes one JSON line, with its text, command
and recorded options, so `run_eval.py replay` can run it again exactly. Test actors (`test…`) and compare
or benchmark actors (`agent:compare…`, `bench…`) are left out, and so are queries that ended in an error.

Written to `<eval-dir>/baseline-<date>.jsonl` (default `~/.specitout/eval`), outside the repository: the
set is the developer's own queries. An existing file is never overwritten (exit 2).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from specitout.config import load_config               # noqa: E402
from specitout.vault.querylog import is_compare_actor, is_test_actor, log_path  # noqa: E402

EVAL_DIR = os.path.expanduser("~/.specitout/eval")

_LATEST = """
  WITH latest AS (SELECT f.* FROM feedback f WHERE f.id = (SELECT MAX(id) FROM feedback g WHERE g.query_id = f.query_id))
  SELECT q.id, q.ts, q.command, q.query, q.args, q.keyword, q.actor, q.weak_match, q.returned, q.error,
         l.useful, l.useful_count, l.absent, l.question,
         (SELECT r.path FROM query_results r WHERE r.query_id = q.id ORDER BY r.rank LIMIT 1) AS top1
  FROM latest l JOIN queries q ON q.id = l.query_id
  WHERE q.ts >= ? ORDER BY q.ts"""


def labelled(db_path: str, days: int) -> list:
    since = (dt.datetime.now() - dt.timedelta(days=days)).isoformat(timespec="seconds")
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute(_LATEST, (since,)).fetchall()
    finally:
        con.close()
    out = []
    for r in rows:
        if is_test_actor(r["actor"]) or is_compare_actor(r["actor"]) or r["error"]:
            continue
        useful = json.loads(r["useful"] or "[]") if r["useful_count"] else []
        label = "useful" if useful else "absent" if r["absent"] else None
        if not label:
            continue
        try:
            args = json.loads(r["args"] or "{}")
        except ValueError:
            args = {}
        out.append({"queryId": r["id"], "ts": r["ts"], "label": label, "command": r["command"],
                    "query": r["query"], "args": args, "keyword": r["keyword"], "useful": useful,
                    "question": r["question"],
                    "recorded": {"top1": r["top1"], "weak_match": bool(r["weak_match"]), "returned": r["returned"]}})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--out")
    ap.add_argument("--eval-dir", default=EVAL_DIR)
    a = ap.parse_args(argv)
    out = a.out or os.path.join(a.eval_dir, f"baseline-{dt.date.today().isoformat()}.jsonl")
    if os.path.exists(out):
        print(json.dumps({"error": f"{out} exists; a baseline set is never overwritten — give --out"}))
        return 2
    db = log_path(load_config({}))
    if not os.path.exists(db):
        print(json.dumps({"error": f"no query log at {db}"}))
        return 2
    rows = labelled(db, a.days)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "x", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    counts = {"useful": sum(1 for r in rows if r["label"] == "useful"),
              "absent": sum(1 for r in rows if r["label"] == "absent")}
    print(json.dumps({"written": out, "days": a.days, "queries": len(rows), **counts,
                      "first": rows[0]["ts"] if rows else None, "last": rows[-1]["ts"] if rows else None}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
