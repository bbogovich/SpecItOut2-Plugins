#!/usr/bin/env python3
"""Export vault notes for question generation on another machine (retrieval proposal 1).

    enrich_export.py --out notes.jsonl [--db <index>] [--skip-prefix P …] [--include-daily]

Reads every indexed note through the runtime's read_note (frontmatter stripped, the same text an agent
sees) and writes one JSON line per note: path, hash (the index content_hash), title, type, project,
keywords, body. Read-only areas (readOnlyPrefixes, e.g. the employer-owned SAP mirror) and daily logs are
left out by default, so their text never leaves this machine.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ["VG_LOG_ENABLED"] = "0"

from specitout.config import load_config          # noqa: E402
from specitout.vault.db import open_db             # noqa: E402
from specitout.vault import query as Q             # noqa: E402

MARK = re.compile(r"\A\[VAULT-START [^\]]*\]\n?|\n?\[VAULT-END [^\]]*\]\Z")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--db")
    ap.add_argument("--skip-prefix", action="append", default=[])
    ap.add_argument("--include-daily", action="store_true")
    a = ap.parse_args()
    cfg = load_config({"db": a.db} if a.db else {})
    if a.db:
        cfg["db"] = a.db
    skip = list(cfg.get("readOnlyPrefixes") or ["SAP/", "SAP-Private/", "SAP-Bridge/"]) + a.skip_prefix
    if not a.include_daily:
        skip.append(cfg.get("dailyDir", "DailyNotes").rstrip("/") + "/")
    db = open_db(cfg["db"], readonly=True, create=False)
    rows = db.all("SELECT path, title, type, project, keywords, content_hash FROM nodes ORDER BY path")
    n = skipped = 0
    with open(os.path.expanduser(a.out), "w", encoding="utf-8") as fh:
        for r in rows:
            if any(r["path"].startswith(p) for p in skip):
                skipped += 1
                continue
            got = Q.read_note(db, cfg, r["path"])
            if "error" in got:
                print("skip:", got["error"], file=sys.stderr)
                skipped += 1
                continue
            kw = r["keywords"] or ""
            try:
                kw = ", ".join(json.loads(kw)) if kw.startswith("[") else kw
            except ValueError:
                pass
            fh.write(json.dumps({"path": r["path"], "hash": r["content_hash"], "title": r["title"] or "",
                                 "type": r["type"] or "", "project": r["project"] or "",
                                 "keywords": kw, "body": MARK.sub("", got["content"]).strip()},
                                ensure_ascii=False) + "\n")
            n += 1
    print(json.dumps({"exported": n, "skipped": skipped, "out": a.out, "skip_prefixes": skip}))


if __name__ == "__main__":
    main()
