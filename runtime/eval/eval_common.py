"""What stage_eval.py and project_eval.py share: the judge loop (request, retry, qrels), the metric helpers,
the label/rows writing and the report output. Development only (not shipped); the scripts import it from
their own folder. What differs stays in each script: the worker source, prompts and cards, `per_query`,
the metric list and the report's layout.
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import math
import os
import random
import re
import sqlite3
import statistics
import subprocess
import sys
import threading
import time
import urllib.request

DEFAULT_JUDGE_MODEL = "google/gemma-4-31b-qat"
DEFAULT_JUDGE_URL = "http://127.0.0.1:1235/v1/chat/completions"
CHUNK = 12


# ── running a worker and writing labels ──────────────────────────────────────

def run_cases(exp, label, cases, worker, pkg, db, env_kv, extra=()):
    """Write the cases, run `worker` (source of a script) in a subprocess for another package version, and
    return (rows file, t0, elapsed seconds). `extra` are further worker arguments."""
    os.makedirs(os.path.join(exp, "rows"), exist_ok=True)
    tmp = os.path.join(exp, "rows", f".{label}.cases.json")
    json.dump(cases, open(tmp, "w"))
    out = os.path.join(exp, "rows", f"{label}.json")
    env = dict(os.environ)
    for kv in env_kv or []:
        k, v = kv.split("=", 1)
        env[k] = v
    t0 = time.time()
    subprocess.run([sys.executable, "-c", worker, pkg, db, tmp, out, *extra], env=env, check=True)
    os.remove(tmp)
    return out, t0


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def save_label(exp, label, info):
    p = os.path.join(exp, "rows", "labels.json")
    meta = json.load(open(p)) if os.path.exists(p) else {}
    meta[label] = info
    json.dump(meta, open(p, "w"), indent=1)


# ── judging ──────────────────────────────────────────────────────────────────

def load_qrels(exp):
    qp = os.path.join(exp, "qrels.json")
    return qp, (json.load(open(qp)) if os.path.exists(qp) else {})


def pool_rows(exp, take):
    """Per query id, the keys `take(row)` returns from every rows file, without repeats."""
    pool: dict = {}
    for f in sorted(os.listdir(os.path.join(exp, "rows"))):
        if not f.endswith(".json") or f.startswith(".") or f == "labels.json":
            continue
        for r in json.load(open(os.path.join(exp, "rows", f))):
            s = pool.setdefault(r["id"], [])
            for p in take(r):
                if p not in s:
                    s.append(p)
    return pool


def open_ro(db_path):
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def note_fields(con, p):
    """A vault note as a judge sees it: title, type, project, summary (240 characters), opening (700)."""
    n = con.execute("SELECT title, type, project, summary FROM nodes WHERE path = ?", (p,)).fetchone()
    f = con.execute("SELECT body FROM node_fts WHERE path = ?", (p,)).fetchone()
    return {"title": n["title"] if n else p, "type": n["type"] if n else "",
            "project": n["project"] if n else "", "summary": (n["summary"] if n else "")[:240],
            "body": " ".join(((f["body"] if f else "") or "").split())[:700]}


def judge_body(model, system, user):
    return {"model": model, "temperature": 0, "max_tokens": 600, "reasoning_effort": "none",
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "g", "strict": True, "schema": {
                "type": "object", "required": ["grades"], "properties": {"grades": {"type": "array", "items": {
                    "type": "object", "required": ["n", "g"], "properties": {"n": {"type": "integer"},
                                                                            "g": {"type": "integer"}}}}}}}}}


def request_grades(url, body):
    """One model call: {number: grade 0..2}. Raises on any failure."""
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        txt = json.loads(r.read())["choices"][0]["message"]["content"]
    return {g["n"]: max(0, min(2, int(g["g"])))
            for g in json.loads(re.search(r"\{.*\}", txt, re.S).group(0))["grades"]}


def judge_loop(pool, cases, qrels, qp, a, system, prepare):
    """Grade every (query, key) of `pool` that has no grade, CHUNK keys per call, three tries each, and keep
    qrels.json current. `prepare(qid, keys)` returns the function that turns a chunk of keys into the user
    message."""
    todo = [(qid, [p for p in ps if p not in qrels.get(qid, {})]) for qid, ps in pool.items() if qid in cases]
    todo = [(q, ps) for q, ps in todo if ps]
    print(f"{sum(len(ps) for _, ps in todo)} pairs to judge over {len(todo)} queries", flush=True)
    lock = threading.Lock()

    def work(item):
        qid, keys = item
        user_of = prepare(qid, keys)
        for i in range(0, len(keys), CHUNK):
            chunk = keys[i:i + CHUNK]
            body = judge_body(a.model, system, user_of(chunk))
            for _ in range(3):
                try:
                    grades = request_grades(a.url, body)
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


# ── metrics and report output ────────────────────────────────────────────────

def dcg(gs):
    return sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(gs))


def fmt(v, kind):
    if v is None:
        return "—"
    return f"{100 * v:.1f}" if kind == "%" else (f"{v:.0f}" if kind == "i" else f"{v:.3f}")


def boot(a, b, n=4000):
    random.seed(7)
    d = [y - x for x, y in zip(a, b)]
    if not d:
        return None
    ms = sorted(statistics.fmean(random.choices(d, k=len(d))) for _ in range(n))
    return statistics.fmean(d), ms[int(0.025 * n)], ms[int(0.975 * n)]


def delta_cell(cell, kind, bt):
    """`cell` with the paired difference of `boot` appended; a * marks an interval that excludes 0."""
    if not bt:
        return cell
    mul = 100 if kind == "%" else 1
    sig = "*" if bt[1] > 0 or bt[2] < 0 else ""
    return cell + (f" ({bt[0] * mul:+.1f}{sig})" if kind in ("%", "i") else f" ({bt[0]:+.3f}{sig})")


def table_header(cols):
    return ["| Metric | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]


def latency_line(label, pq_label):
    xs = sorted(m["ms"] for m in pq_label.values())
    return f"\n{label}: latency p50 {xs[len(xs) // 2]:.0f} ms, p95 {xs[int(.95 * len(xs))]:.0f} ms, n={len(xs)}"


def emit(lines, out):
    text = "\n".join(lines)
    print(text)
    if out:
        open(out, "w").write(text + "\n")
