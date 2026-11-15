#!/usr/bin/env python3
"""sio-cost — token cost of agent work, per task, per issue and per requirement (P77).

    sio-cost mark TASK [--issue N] [--requirements R,..]     marks the start of a task (found later in the transcript)
    sio-cost record [--issue N] [--requirements R,..] [--transcript PATH] [--comment] [--harness H]
                                 tokens since the previous record, split by mark; appended to costs.jsonl
    sio-cost session [--transcript PATH]                      the whole session's totals, by model (nothing written)
    sio-cost report [--by requirement|issue|task|model] [--page]
                                 totals from costs.jsonl; --page writes the site's costs/index.md

How it works: Claude Code writes each session to ~/.claude/projects/<cwd>/<session>.jsonl, and each subagent
to <session>/subagents/agent-*.jsonl. Every assistant message carries the model and its usage; a streamed
response repeats its request id, so usage is taken once per request. The marks are the `sio-cost mark` commands
themselves, found in the transcript with their timestamps: nothing is stored between calls. A record covers
the time since the previous `sio-cost record` in the same session.

Where it writes: the `costs` path of the ledger block in `.specitout/docs.json` (the implementation site's
`costs/costs.jsonl`), else `.specitout/costs.jsonl`. One JSON object per line and task: date, session,
harness, issue, requirements, task, model, tokens (input, output, cache_read, cache_write, requests), and
usd when `pricing` (per million tokens, per model) is set in ~/.claude/specitout.json. Tokens shared by several
requirements are divided equally among them in reports. Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

CONFIG = Path.home() / ".claude" / "specitout.json"
MARK = re.compile(r"\bsio-cost\s+mark\s+([\w.:/-]+)")
RECORD = re.compile(r"\bsio-cost\s+record\b")
KEYS = ("input", "output", "cache_read", "cache_write")


def config() -> dict:
    try:
        return json.loads(CONFIG.read_text())
    except (OSError, ValueError):
        return {}


def find_root(start: Path) -> Path:
    for d in [start, *start.parents]:
        if (d / ".specitout").exists():
            return d
    return start


def costs_path(root: Path) -> Path:
    try:
        led = json.loads((root / ".specitout" / "docs.json").read_text()).get("ledger") or {}
        if led.get("costs"):
            return (root / led["costs"]).resolve()
    except (OSError, ValueError):
        pass
    return root / ".specitout" / "costs.jsonl"


def current_transcript(cwd: Path) -> Path | None:
    """The newest session file of the project the session started in (Claude Code's naming)."""
    projects = Path.home() / ".claude" / "projects"
    for d in [cwd, *cwd.parents]:
        cand = projects / re.sub(r"[^A-Za-z0-9]", "-", str(d))
        files = sorted(cand.glob("*.jsonl"), key=lambda p: p.stat().st_mtime) if cand.exists() else []
        if files:
            return files[-1]
    return None


def read_events(path: Path) -> tuple[list[dict], list[tuple[str, str, str]]]:
    """(usage events, commands): usage once per request; commands are (timestamp, kind, task) for marks and records."""
    by_req: dict[str, dict] = {}
    cmds: list[tuple[str, str, str]] = []
    files = [path] + sorted((path.parent / path.stem / "subagents").glob("agent-*.jsonl"))
    for f in files:
        sub = f != path
        for line in f.open(errors="replace"):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            m = d.get("message") or {}
            if not isinstance(m, dict):
                continue
            ts = d.get("timestamp") or ""
            if d.get("type") == "assistant" and m.get("usage"):
                u = m["usage"]
                key = d.get("requestId") or m.get("id") or f"{f.name}:{ts}"
                ev = {"ts": ts, "model": m.get("model") or "unknown", "subagent": sub,
                      "input": u.get("input_tokens") or 0, "output": u.get("output_tokens") or 0,
                      "cache_read": u.get("cache_read_input_tokens") or 0,
                      "cache_write": u.get("cache_creation_input_tokens") or 0}
                old = by_req.get(key)
                if old is None or ev["output"] >= old["output"]:
                    by_req[key] = ev
            if not sub and isinstance(m.get("content"), list):
                for c in m["content"]:
                    if c.get("type") == "tool_use" and c.get("name") == "Bash":
                        cmd = (c.get("input") or {}).get("command", "")
                        for mm in MARK.finditer(cmd):
                            cmds.append((ts, "mark", mm.group(1)))
                        if RECORD.search(cmd):
                            cmds.append((ts, "record", ""))
    return sorted(by_req.values(), key=lambda e: e["ts"]), sorted(cmds)


def tally(events: list[dict]) -> dict:
    out: dict[str, dict] = {}
    for e in events:
        t = out.setdefault(e["model"], {**{k: 0 for k in KEYS}, "requests": 0, "subagent_requests": 0})
        for k in KEYS:
            t[k] += e[k]
        t["requests"] += 1
        t["subagent_requests"] += 1 if e["subagent"] else 0
    return out


def usd(model: str, t: dict, pricing: dict) -> float | None:
    p = pricing.get(model) or next((v for k, v in pricing.items() if k.endswith("*") and model.startswith(k[:-1])), None)
    if not p:
        return None
    return round(sum(t[k] * float(p.get(k, 0)) for k in KEYS) / 1e6, 4)


def segments(events: list[dict], cmds: list[tuple[str, str, str]], now: str) -> list[tuple[str, list[dict]]]:
    """Since the previous record (excluding the current call): events split at each mark, first part 'unmarked'."""
    records = [ts for ts, k, _ in cmds if k == "record" and ts < now]
    start = records[-2] if len(records) >= 2 else ""      # the last record seen is the current invocation
    marks = [(ts, task) for ts, k, task in cmds if k == "mark" and start <= ts <= now]
    bounds = [(start, "unmarked")] + marks
    segs = []
    for i, (ts, task) in enumerate(bounds):
        end = bounds[i + 1][0] if i + 1 < len(bounds) else "￿"
        evs = [e for e in events if ts <= e["ts"] < end]
        if evs:
            segs.append((task, evs))
    return segs


def cmd_record(a) -> int:
    cwd = Path.cwd()
    tr = Path(a.transcript) if a.transcript else current_transcript(cwd)
    if not tr or not tr.exists():
        print(json.dumps({"error": "no session transcript found; pass --transcript PATH"}))
        return 1
    events, cmds = read_events(tr)
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    segs = segments(events, cmds, now)
    pricing = config().get("pricing") or {}
    root = find_root(cwd)
    out = costs_path(root)
    reqs = [r for r in (a.requirements or "").split(",") if r]
    lines, total = [], {**{k: 0 for k in KEYS}, "requests": 0}
    for task, evs in segs:
        for model, t in tally(evs).items():
            row = {"date": now[:10], "session": tr.stem, "harness": a.harness, "issue": a.issue, "requirements": reqs,
                   "task": task, "model": model, "tokens": t}
            cost = usd(model, t, pricing)
            if cost is not None:
                row["usd"] = cost
            lines.append(row)
            for k in KEYS + ("requests",):
                total[k] += t[k]
    if not a.dry_run and lines:
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("a") as f:
            for r in lines:
                f.write(json.dumps(r, separators=(",", ":")) + "\n")
    est = [r["usd"] for r in lines if "usd" in r]
    summary = {"recorded": 0 if a.dry_run else len(lines), "file": str(out), "session": tr.stem,
               "tasks": [{"task": r["task"], "model": r["model"], **r["tokens"], **({"usd": r["usd"]} if "usd" in r else {})} for r in lines],
               "total": {**total, **({"usd": round(sum(est), 4)} if est and len(est) == len(lines) else {})}}
    if a.comment and a.issue and lines and not a.dry_run:
        body = ["**Token cost** (sio-cost, session " + tr.stem[:8] + ")", "", "| Task | Model | Input | Output | Cache read | Cache write |", "|---|---|---|---|---|---|"]
        body += [f"| {r['task']} | {r['model']} | {r['tokens']['input']:,} | {r['tokens']['output']:,} | {r['tokens']['cache_read']:,} | {r['tokens']['cache_write']:,} |" for r in lines]
        body += [f"| **total** | | {total['input']:,} | {total['output']:,} | {total['cache_read']:,} | {total['cache_write']:,} |"]
        if reqs:
            body += ["", "Requirements: " + ", ".join(reqs)]
        sio = Path(__file__).resolve().parent.parent / "bin" / "sio"
        r = subprocess.run([str(sio), "issues", "comment", str(a.issue), "--body", "\n".join(body)], capture_output=True, text=True)
        summary["comment"] = "posted" if r.returncode == 0 else (r.stdout or r.stderr).strip()[:200]
    print(json.dumps(summary, indent=1))
    return 0


def cmd_report(a) -> int:
    root = find_root(Path.cwd())
    path = costs_path(root)
    rows = [json.loads(l) for l in path.open()] if path.exists() else []
    agg: dict[str, dict] = {}
    for r in rows:
        keys = {"requirement": r.get("requirements") or ["(none)"], "issue": [str(r.get("issue") or "(none)")],
                "task": [r.get("task")], "model": [r.get("model")]}[a.by]
        share = 1 / len(keys)
        for k in keys:
            t = agg.setdefault(k, {**{x: 0.0 for x in KEYS}, "usd": 0.0, "records": 0})
            for x in KEYS:
                t[x] += r["tokens"].get(x, 0) * share
            t["usd"] += (r.get("usd") or 0) * share
            t["records"] += 1
    table = sorted(({"key": k, **{x: round(v) if x in KEYS else round(v, 4) if x == "usd" else v for x, v in t.items()}}
                    for k, t in agg.items()), key=lambda r: -(r["input"] + r["output"] + r["cache_read"] + r["cache_write"]))
    if a.page:
        page = path.parent / "index.md"
        md = ["# Token cost", "", f"<!-- generated by `sio-cost report --page` from {path.name}; never edit -->", "",
              f"By {a.by}. Tokens shared by several requirements are divided equally. Money is an estimate from the configured price table.", "",
              f"| {a.by.capitalize()} | Input | Output | Cache read | Cache write | Est. USD | Records |", "|---|---|---|---|---|---|---|"]
        md += [f"| {r['key']} | {r['input']:,} | {r['output']:,} | {r['cache_read']:,} | {r['cache_write']:,} | {r['usd'] or '—'} | {r['records']} |" for r in table]
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text("\n".join(md) + "\n")
        print(json.dumps({"page": str(page), "rows": len(table)}))
    else:
        print(json.dumps({"by": a.by, "file": str(path), "rows": table}, indent=1))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="sio-cost", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="op", required=True)
    s = sub.add_parser("mark"); s.add_argument("task"); s.add_argument("--issue"); s.add_argument("--requirements")
    s = sub.add_parser("record"); s.add_argument("--issue"); s.add_argument("--requirements"); s.add_argument("--transcript")
    s.add_argument("--comment", action="store_true"); s.add_argument("--harness", default="claude"); s.add_argument("--dry-run", action="store_true")
    s = sub.add_parser("session"); s.add_argument("--transcript")
    s = sub.add_parser("report"); s.add_argument("--by", choices=["requirement", "issue", "task", "model"], default="requirement")
    s.add_argument("--page", action="store_true")
    a = ap.parse_args(argv)
    if a.op == "mark":
        print(json.dumps({"mark": a.task, "issue": a.issue, "requirements": a.requirements,
                          "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}))
        return 0
    if a.op == "record":
        return cmd_record(a)
    if a.op == "session":
        tr = Path(a.transcript) if a.transcript else current_transcript(Path.cwd())
        if not tr:
            print(json.dumps({"error": "no session transcript found"}))
            return 1
        events, _ = read_events(tr)
        pricing = config().get("pricing") or {}
        print(json.dumps({"session": tr.stem, "by_model": {m: {**t, **({"usd": usd(m, t, pricing)} if usd(m, t, pricing) is not None else {})}
                                                          for m, t in tally(events).items()}}, indent=1))
        return 0
    return cmd_report(a)


if __name__ == "__main__":
    sys.exit(main())
