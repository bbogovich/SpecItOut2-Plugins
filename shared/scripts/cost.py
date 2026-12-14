#!/usr/bin/env python3
"""sio-cost — token cost of agent work, per task, per issue and per requirement (P77).

    sio-cost mark TASK [--issue N] [--requirements R,..]     marks the start of a task (found later in the transcript)
    sio-cost record [--issue N] [--requirements R,..] [--transcript PATH] [--comment] [--harness H]
                                 tokens since the previous record, split by mark; appended to costs.jsonl
    sio-cost session [--transcript PATH]                      the whole session's totals, by model (nothing written)
    sio-cost report [--by requirement|issue|task|model|agent] [--page]
                                 totals from costs.jsonl; --page writes the site's costs/index.md

How it works: Claude Code writes each session to ~/.claude/projects/<cwd>/<session>.jsonl, and each subagent
to <session>/subagents/agent-*.jsonl. Every assistant message carries the model and its usage; a streamed
response repeats its request id, so usage is taken once per request. The marks are the `sio-cost mark` commands
themselves, found in the transcripts with their timestamps: nothing is stored between calls. The transcript is
the one named by --transcript, else the file of CLAUDE_CODE_SESSION_ID (set in Claude Code's shells, subagents'
too), else the newest of the project folder. A record knows who called it: the record command in a transcript
with no result yet and the same --issue and --dry-run as this call (inside Claude Code, without --transcript, it
reads again every 0.25 s for up to 10 s until that command is there, else exits 1 recording nothing; elsewhere
the session). Only a command at the start of a simple command counts, not one that mentions it. A subagent's
record covers its own events since the later of its previous successful record and the session's; the
session's covers its own since its previous one, plus each subagent's events that no record of that subagent
covers. A failed, --dry-run or --help record moves no boundary. A forked subagent's transcript replays its
parent's messages: a request that is in the session's file is counted once, for the session. Each record
names its `agent`: `main`, or the agent type of the subagent's meta file; `report --by agent` totals it.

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
import time
from pathlib import Path

CONFIG = Path.home() / ".claude" / "specitout.json"
# A command stands at the start of a simple command: after the start, a newline, `;`, `&`, `|` or `(`, then
# `VAR=value` assignments and a folder prefix (`$M/release/x/bin/`, `"$P"/bin/`); `grep "sio-cost record"` and
# `echo sio-cost mark a` only mention it.
CMD_POS = r"""(?:^|[\n;&|(])[ \t]*(?:\w+=(?:"[^"]*"|'[^']*'|\S*)[ \t]+)*(?:[^\s;&|()]*/)?"""
MARK = re.compile(CMD_POS + r"sio-cost[ \t]+mark[ \t]+([\w.:/-]+)", re.M)
RECORD = re.compile(CMD_POS + r"sio-cost[ \t]+record\b", re.M)
WAIT_SECONDS, WAIT_STEP = 10.0, 0.25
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
    """The transcript of the calling session: the file of CLAUDE_CODE_SESSION_ID when it exists (set in Claude
    Code's shells, subagents' too), else the newest session file of the project the session started in."""
    projects = Path.home() / ".claude" / "projects"
    cands = [projects / re.sub(r"[^A-Za-z0-9]", "-", str(d)) for d in [cwd, *cwd.parents]]
    sid = re.sub(r"[^\w-]", "", os.environ.get("CLAUDE_CODE_SESSION_ID") or "")
    if sid:
        for cand in cands:
            if (cand / f"{sid}.jsonl").is_file():
                return cand / f"{sid}.jsonl"
        found = sorted(projects.glob(f"*/{sid}.jsonl")) if projects.is_dir() else []
        if found:
            return found[0]
    for cand in cands:
        files = sorted(cand.glob("*.jsonl"), key=lambda p: p.stat().st_mtime) if cand.exists() else []
        if files:
            return files[-1]
    return None


ARG_END = re.compile(r"&&|\|\||;|\||\n|\)")
ISSUE_ARG = re.compile(r"--issue(?:\s+|=)[\"']?#?([^\s\"';&|)]+)")


def read_events(path: Path) -> tuple[list[dict], list[dict], dict[str, str]]:
    """(usage events, commands, agent types).

    Events carry `agent`: `main`, or the subagent's id; usage is taken once per request ID, the most output
    winning, and a request that also appears in the session's own file (a forked subagent replays its parent's
    messages) belongs to the session. Commands are the marks and records of every transcript, as dicts of
    ts, kind (mark|record), task, agent, issue, status (pending: no result yet; error; ok) and counts (a record
    that moves the boundary: not --dry-run, not --help). One command string may hold several of them."""
    cands: dict[str, list[dict]] = {}
    cmds: list[dict] = []
    types: dict[str, str] = {}
    files = [("main", path)] + [(f.stem[len("agent-"):], f) for f in sorted((path.parent / path.stem / "subagents").glob("agent-*.jsonl"))]
    for agent, f in files:
        if agent != "main":
            try:
                types[agent] = json.loads(f.with_suffix(".meta.json").read_text()).get("agentType") or "unknown"
            except (OSError, ValueError, AttributeError):
                types[agent] = "unknown"
        uses: dict[str, tuple[str, str]] = {}
        results: dict[str, bool] = {}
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
                cands.setdefault(key, []).append(
                    {"ts": ts, "model": m.get("model") or "unknown", "agent": agent,
                     "input": u.get("input_tokens") or 0, "output": u.get("output_tokens") or 0,
                     "cache_read": u.get("cache_read_input_tokens") or 0,
                     "cache_write": u.get("cache_creation_input_tokens") or 0})
            if isinstance(m.get("content"), list):
                for c in m["content"]:
                    if not isinstance(c, dict):
                        continue
                    if c.get("type") == "tool_result" and c.get("tool_use_id"):
                        results[c["tool_use_id"]] = bool(c.get("is_error"))
                    elif c.get("type") == "tool_use" and c.get("name") == "Bash":
                        uses[c.get("id") or f"{f.name}:{ts}"] = (ts, (c.get("input") or {}).get("command") or "")
        for uid, (ts, cmd) in uses.items():
            status = "pending" if uid not in results else "error" if results[uid] else "ok"
            for mm in MARK.finditer(cmd):
                cmds.append({"ts": ts, "kind": "mark", "task": mm.group(1), "agent": agent, "issue": None,
                             "status": status, "counts": False})
            for mm in RECORD.finditer(cmd):
                rest = cmd[mm.end():]
                rest = rest[:ARG_END.search(rest).start()] if ARG_END.search(rest) else rest
                im = ISSUE_ARG.search(rest)
                dry = bool(re.search(r"(?<![\w-])--dry-run\b", rest))
                helped = bool(re.search(r"(?<![\w-])(?:--help|-h)(?![\w-])", rest))
                cmds.append({"ts": ts, "kind": "record", "task": "", "agent": agent, "issue": im.group(1) if im else None,
                             "status": status, "dry": dry, "counts": not (dry or helped) and status == "ok"})
    events = []
    for evs in cands.values():
        pool = [e for e in evs if e["agent"] == "main"] or evs
        best = pool[0]
        for e in pool[1:]:
            if e["output"] > best["output"] or (e["output"] == best["output"] and e["ts"] < best["ts"]):
                best = e
        events.append(best)
    return sorted(events, key=lambda e: e["ts"]), sorted(cmds, key=lambda c: c["ts"]), types


def tally(events: list[dict]) -> dict:
    out: dict[str, dict] = {}
    for e in events:
        t = out.setdefault(e["model"], {**{k: 0 for k in KEYS}, "requests": 0, "subagent_requests": 0})
        for k in KEYS:
            t[k] += e[k]
        t["requests"] += 1
        t["subagent_requests"] += 1 if e["agent"] != "main" else 0
    return out


def usd(model: str, t: dict, pricing: dict) -> float | None:
    p = pricing.get(model) or next((v for k, v in pricing.items() if k.endswith("*") and model.startswith(k[:-1])), None)
    if not p:
        return None
    return round(sum(t[k] * float(p.get(k, 0)) for k in KEYS) / 1e6, 4)


def windows(events: list[dict], cmds: list[dict], caller: str, at: str) -> list[dict]:
    """The events a record called by `caller` (`main` or a subagent's id) at time `at` covers.
    A subagent: its own events since the later of its previous successful record and the session's.
    The session: its own events since its previous successful record, and each subagent's events since the
    later of that subagent's previous successful record and its own. Nothing is covered twice."""
    def prev(agent: str) -> str:
        return max((c["ts"] for c in cmds if c["kind"] == "record" and c["counts"] and c["agent"] == agent and c["ts"] < at), default="")
    main_prev = prev("main")
    out = []
    for e in events:
        if e["ts"] > at or (caller != "main" and e["agent"] != caller):
            continue
        lo = main_prev if e["agent"] == "main" else max(main_prev, prev(e["agent"]))
        if e["ts"] > lo:
            out.append(e)
    return out


def segments(events: list[dict], cmds: list[dict], caller: str, at: str) -> list[tuple[str, str, list[dict]]]:
    """(task, agent, events): the covered events split at the caller's own marks; the first part is `unmarked`."""
    covered = windows(events, cmds, caller, at)
    start = max((c["ts"] for c in cmds if c["kind"] == "record" and c["counts"] and c["agent"] == caller and c["ts"] < at), default="")
    if caller != "main":
        start = max(start, max((c["ts"] for c in cmds if c["kind"] == "record" and c["counts"] and c["agent"] == "main" and c["ts"] < at), default=""))
    marks = [(c["ts"], c["task"]) for c in cmds if c["kind"] == "mark" and c["agent"] == caller and start < c["ts"] <= at]
    bounds = [("", "unmarked")] + marks
    buckets: dict[tuple[str, str], list[dict]] = {}
    for e in covered:
        task = [t for ts, t in bounds if ts <= e["ts"]][-1]
        buckets.setdefault((task, e["agent"]), []).append(e)
    return [(task, agent, evs) for (task, agent), evs in buckets.items()]


def caller_of(cmds: list[dict], issue: str | None, dry: bool) -> dict | None:
    """The record command this call was made from: the newest one with no result yet; with several pending
    (parallel subagents), those naming this call's issue, then its --dry-run."""
    pend = [c for c in cmds if c["kind"] == "record" and c["status"] == "pending"]
    for keep in (lambda c: c["issue"] == issue, lambda c: c["dry"] == dry):
        if len(pend) > 1 and any(keep(c) for c in pend):
            pend = [c for c in pend if keep(c)]
    return pend[-1] if pend else None


def own_command(cmds: list[dict], issue: str | None, dry: bool) -> dict | None:
    """The newest pending record command of this call: the same --issue and --dry-run (another agent's is not)."""
    mine = [c for c in cmds if c["kind"] == "record" and c["status"] == "pending" and c["issue"] == issue and c["dry"] == dry]
    return mine[-1] if mine else None


def cmd_record(a) -> int:
    cwd = Path.cwd()
    issue = (a.issue or "").lstrip("#") or None
    waits = bool(os.environ.get("CLAUDECODE")) and not a.transcript
    deadline = time.monotonic() + WAIT_SECONDS
    while True:
        tr = Path(a.transcript) if a.transcript else current_transcript(cwd)
        if not tr or not tr.exists():
            print(json.dumps({"error": "no session transcript found; pass --transcript PATH"}))
            return 1
        events, cmds, types = read_events(tr)
        me = own_command(cmds, issue, a.dry_run) if waits else caller_of(cmds, issue, a.dry_run)
        if me or not waits:
            break
        if time.monotonic() >= deadline:
            print(json.dumps({"error": "this command is not in the transcript yet; run it again"}))
            return 1
        time.sleep(WAIT_STEP)
    now = me["ts"] if me else dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    who = me["agent"] if me else "main"
    segs = segments(events, cmds, who, now)
    pricing = config().get("pricing") or {}
    root = find_root(cwd)
    out = costs_path(root)
    reqs = [r for r in (a.requirements or "").split(",") if r]
    lines, total = [], {**{k: 0 for k in KEYS}, "requests": 0}
    for task, agent, evs in segs:
        for model, t in tally(evs).items():
            row = {"date": now[:10], "session": tr.stem, "harness": a.harness, "issue": a.issue, "requirements": reqs,
                   "task": task, "agent": "main" if agent == "main" else types.get(agent, "unknown"), "model": model, "tokens": t}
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
               "tasks": [{"task": r["task"], "agent": r["agent"], "model": r["model"], **r["tokens"], **({"usd": r["usd"]} if "usd" in r else {})} for r in lines],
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
                "task": [r.get("task")], "model": [r.get("model")], "agent": [r.get("agent") or "(none)"]}[a.by]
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
    s = sub.add_parser("report"); s.add_argument("--by", choices=["requirement", "issue", "task", "model", "agent"], default="requirement")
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
        events, _, _ = read_events(tr)
        pricing = config().get("pricing") or {}
        print(json.dumps({"session": tr.stem, "by_model": {m: {**t, **({"usd": usd(m, t, pricing)} if usd(m, t, pricing) is not None else {})}
                                                          for m, t in tally(events).items()}}, indent=1))
        return 0
    return cmd_report(a)


if __name__ == "__main__":
    sys.exit(main())
