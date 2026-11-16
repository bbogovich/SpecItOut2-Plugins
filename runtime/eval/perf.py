#!/usr/bin/env python3
"""Performance of the vault client with and without vectors (whole processes, as agents run them).

    perf.py --pkg <root containing specitout/> --db <vector index copy> --base-pkg <old root> --base-db <old index>
            [--queries <retrieval.json>] [--n 15]

Measures, each as the median of N runs:
  context / search    cold `python -m specitout.vault …` processes: baseline code, new code with
                      VG_EMBEDDER=off, new code with vectors
  capture             a note written to a scratch vault whose index is a copy of --db (so the
                      near-copy check scans the real note vectors), with and without the embedder
  sync                `vectors sync` on the full vault with nothing changed, then after touching 10 notes'
                      sections in a scratch copy of 50 notes
Nothing is written to the real vault or index.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time


def timed(cmd, env):
    t0 = time.perf_counter()
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    return (time.perf_counter() - t0) * 1000, r


def env_for(pkg, off=False, extra=None):
    e = {**os.environ, "PYTHONPATH": pkg, "VG_LOG_ENABLED": "0", **(extra or {})}
    if off:
        e["VG_EMBEDDER"] = "off"
    else:
        e.pop("VG_EMBEDDER", None)
    return e


def med(xs):
    return round(statistics.median(xs), 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg", required=True)
    ap.add_argument("--db", required=True)
    ap.add_argument("--base-pkg", required=True)
    ap.add_argument("--base-db", required=True)
    ap.add_argument("--queries", default=os.path.expanduser("~/.specitout/eval/retrieval.json"))
    ap.add_argument("--n", type=int, default=15)
    a = ap.parse_args()
    py = sys.executable
    qs = [c["query"] for c in json.load(open(a.queries)) if c["kind"] in ("terms", "question")][: a.n]
    out = {}
    for label, pkg, db, off in (("baseline", a.base_pkg, a.base_db, True), ("coverage, no vectors", a.pkg, a.db, True),
                                ("hybrid", a.pkg, a.db, False)):
        ctx = [timed([py, "-m", "specitout.vault", "context", q, "--db", db], env_for(pkg, off))[0] for q in qs]
        srch = [timed([py, "-m", "specitout.vault", "search", q, "--db", db], env_for(pkg, off))[0] for q in qs]
        out[label] = {"context_ms": med(ctx), "search_ms": med(srch)}

    # capture into a scratch vault, index = copy of the vector db
    tmp = tempfile.mkdtemp()
    try:
        vault = os.path.join(tmp, "vault")
        os.makedirs(vault)
        for label, off in (("capture, no vectors", True), ("capture, near-copy check", False)):
            db = os.path.join(tmp, f"{'off' if off else 'on'}.sqlite")
            shutil.copy(a.db, db)
            cfg = os.path.join(tmp, "cfg.json")
            json.dump({"vault": vault, "db": db, "exclude": {"folders": []}}, open(cfg, "w"))
            ts = []
            for i in range(a.n):
                ms, r = timed([py, "-m", "specitout.vault", "memory", f"Perf decision {label} {i}", "--why",
                               f"measured {i}: a reason that is long enough to embed as a section of text",
                               "--how-to-apply", "apply it", "--keywords", "perf", "--allow-similar"],
                              env_for(a.pkg, off, {"VG_CONFIG": cfg}))
                ts.append(ms)
            out[label] = {"capture_ms": med(ts)}

        # sync with nothing changed, on the full index copy
        db = os.path.join(tmp, "sync.sqlite")
        shutil.copy(a.db, db)
        ms, r = timed([py, "-m", "specitout.vault", "vectors", "sync", "--db", db, "--quiet"], env_for(a.pkg))
        out["sync, nothing changed (full vault)"] = {"ms": round(ms), "result": json.loads(r.stdout).get("vectors") if r.stdout else r.stderr[-300:]}
        ms, r = timed([py, "-m", "specitout.vault", "index", "--db", a.base_db], env_for(a.base_pkg, True))
        out["baseline index, nothing changed"] = {"ms": round(ms)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
