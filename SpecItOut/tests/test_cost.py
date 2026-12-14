#!/usr/bin/env python3
"""sio-cost: records made inside subagents (R-PLUG-022 C5, C6, C10-C15, TC-3) and from a transcript (TC-2), on
scratch transcripts in an isolated HOME and project. Runs against the staged plugin's scripts/cost.py."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
tmp = Path(tempfile.mkdtemp()).resolve()
home = tmp / "home"
proj = tmp / "proj"
(proj / ".specitout").mkdir(parents=True)
(home / ".claude").mkdir(parents=True)
env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_SESSION_ID"}
env["HOME"] = str(home)
fails = 0
SID = "11111111-aaaa-bbbb-cccc-000000000001"
sess = tmp / f"{SID}.jsonl"
subs = tmp / SID / "subagents"
subs.mkdir(parents=True)
CLI = "sio-cost"


def expect(name, ok, detail=""):
    global fails
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f" — {detail}"))
    fails += 0 if ok else 1


def ts(n):
    return f"2026-01-01T00:00:{n:02d}.000Z"


def add(path, n, req, out, cmd=None, tid=None, model="claude-test"):
    """An assistant line with `out` output tokens, optionally issuing a Bash command."""
    content = [{"type": "text", "text": "x"}]
    if cmd:
        content = [{"type": "tool_use", "id": tid, "name": "Bash", "input": {"command": cmd}}]
    msg = {"role": "assistant", "model": model, "content": content,
           "usage": {"input_tokens": 1, "output_tokens": out, "cache_read_input_tokens": 100, "cache_creation_input_tokens": 10}}
    with path.open("a") as f:
        f.write(json.dumps({"type": "assistant", "timestamp": ts(n), "requestId": req, "message": msg}) + "\n")


def result(path, n, tid, error=False):
    with path.open("a") as f:
        f.write(json.dumps({"type": "user", "timestamp": ts(n), "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": tid, "is_error": error, "content": "x"}]}}) + "\n")


def agent(aid, kind=None):
    p = subs / f"agent-{aid}.jsonl"
    p.write_text("")
    if kind:
        (subs / f"agent-{aid}.meta.json").write_text(json.dumps({"agentType": kind}))
    return p


def cost(*args, cwd=proj, extra=None):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "cost.py"), *args], capture_output=True, text=True,
                       cwd=cwd, env={**env, **(extra or {})})
    try:
        return r.returncode, json.loads(r.stdout)
    except ValueError:
        return r.returncode, {"raw": r.stdout + r.stderr}


def rows():
    f = proj / ".specitout" / "costs.jsonl"
    return [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []


def outs(rs):
    return sum(r["tokens"]["output"] for r in rs)


# --- TC-2: a transcript with a repeated request, a mark, and a final record -------------------------------------
t2 = tmp / "t2.jsonl"
add(t2, 1, "r1", 5)
add(t2, 1, "r1", 9)                                  # the same request repeated: counted once, output 9
add(t2, 3, "r2", 4, f"{CLI} mark build", "tm")
result(t2, 3, "tm")
add(t2, 5, "r3", 2, f"{CLI} record --issue 7", "tr")
(home / ".claude" / "specitout.json").write_text(json.dumps({"pricing": {"claude-*": {"input": 3}}}))
code, d = cost("record", "--transcript", str(t2), "--dry-run", "--issue", "7")
tk = {t["task"]: t for t in d.get("tasks", [])}
expect("dry run prints unmarked and build, the repeated request once", set(tk) == {"unmarked", "build"} and tk["unmarked"]["output"] == 9
       and tk["unmarked"]["requests"] == 1 and tk["build"]["output"] == 6, d)
expect("a configured price gives each row usd", all("usd" in t for t in tk.values()), d)
expect("a dry run writes nothing", not rows() and d.get("recorded") == 0, d)
code, d = cost("record", "--transcript", str(tmp / "missing.jsonl"))
expect("no transcript exits 1", code == 1 and "no session transcript" in d.get("error", ""), d)
(home / ".claude" / "specitout.json").write_text("{}")

# --- C2: CLAUDE_CODE_SESSION_ID picks the session's transcript, else the newest -----------------------------------
mangled = "".join(c if c.isalnum() else "-" for c in str(proj))
pf = home / ".claude" / "projects" / mangled
pf.mkdir(parents=True)
mine, newer = pf / "22222222-0000-0000-0000-00000000000a.jsonl", pf / "33333333-0000-0000-0000-00000000000b.jsonl"
mine.write_text("")
newer.write_text("")
os.utime(mine, (1, 1))
code, d = cost("session")
expect("without a session ID the newest file is used", d.get("session") == newer.stem, d)
code, d = cost("session", extra={"CLAUDE_CODE_SESSION_ID": mine.stem})
expect("CLAUDE_CODE_SESSION_ID picks that session's file", d.get("session") == mine.stem, d)
other = home / ".claude" / "projects" / "-elsewhere"
other.mkdir()
(other / "44444444-0000-0000-0000-00000000000c.jsonl").write_text("")
code, d = cost("session", extra={"CLAUDE_CODE_SESSION_ID": "44444444-0000-0000-0000-00000000000c"})
expect("a session file in another project folder is found by its ID", d.get("session", "").startswith("44444444"), d)
code, d = cost("session", extra={"CLAUDE_CODE_SESSION_ID": "55555555-no-such-session"})
expect("an unknown session ID falls back to the newest file", d.get("session") == newer.stem, d)

# --- TC-3: a session and subagents that record ---------------------------------------------------------------------
A, B, C, D = agent("aaa", "implementer"), agent("bbb", "auditor"), agent("ccc"), agent("ddd", "forked")
add(sess, 1, "m1", 10)
add(A, 2, "a1", 20)
add(A, 3, "a-mark", 2, f"{CLI} mark build --issue 2", "a-m")
result(A, 3, "a-m")
add(A, 4, "a2", 30)
add(A, 5, "a-rec1", 1, f"{CLI} record --issue 2", "a-r1")
add(B, 2, "b1", 40)
add(B, 5, "b-rec-err", 1, f"{CLI} record --issue 3", "b-r1")
result(B, 5, "b-r1", error=True)
add(B, 6, "b-rec-dry", 1, f"{CLI} record --issue 3 --dry-run", "b-r2")
result(B, 6, "b-r2")
add(B, 7, "b-rec", 1, f"{CLI} record --issue 3", "b-r3")
code, d = cost("record", "--transcript", str(sess), "--issue", "2")
r1 = rows()
expect("two records pending: the one naming the issue is the caller's; it holds its subagent's own tokens only",
       code == 0 and {r.get("agent") for r in r1} == {"implementer"} and outs(r1) == 53 and {r["task"] for r in r1} == {"unmarked", "build"}, (d, r1))
result(A, 5, "a-r1")
code, d = cost("record", "--transcript", str(sess), "--issue", "3")
r2 = rows()[len(r1):]
expect("a failed and a dry-run record move no boundary", {r.get("agent") for r in r2} == {"auditor"} and outs(r2) == 43, r2)
result(B, 7, "b-r3")
add(A, 8, "a3", 5)
add(A, 9, "a-rec2", 1, f"{CLI} record --issue 2", "a-r2")
code, d = cost("record", "--transcript", str(sess), "--issue", "2")
r3 = rows()[len(r1) + len(r2):]
expect("a second record in the same subagent holds only what followed the first", outs(r3) == 6 and {r.get("agent") for r in r3} == {"implementer"}, r3)
result(A, 9, "a-r2")
add(C, 10, "c1", 7)                                    # a subagent that never recorded, no meta file
add(D, 1, "m1", 10)                                    # a forked subagent replays its parent's request ...
add(D, 11, "d1", 4)                                    # ... and then spends its own
add(sess, 20, "m2", 11)
add(sess, 21, "m-rec", 1, f"{CLI} mark wrap --issue 2 && {CLI} record --issue 2", "m-r")
code, d = cost("record", "--transcript", str(sess), "--issue", "2")
r4 = rows()[len(r1) + len(r2) + len(r3):]
by = {}
for r in r4:
    by[r.get("agent")] = by.get(r.get("agent"), 0) + r["tokens"]["output"]
expect("the session's record holds its own tokens and the subagents' that no record covers, once each (a fork's replay counts for the parent)",
       by == {"main": 22, "unknown": 7, "forked": 4}, by)
expect("the session's marks split it, also in one command with a record", {r["task"] for r in r4 if r.get("agent") == "main"} == {"unmarked", "wrap"}, r4)
code, s = cost("session", "--transcript", str(sess))
tot = sum(m["output"] for m in s["by_model"].values())
expect("the records sum to the session's total", outs(rows()) == tot == 135, (outs(rows()), tot))
expect("the input, cache and request counts sum as well", sum(r["tokens"]["requests"] for r in rows()) == sum(m["requests"] for m in s["by_model"].values()), s)
code, d = cost("record", "--transcript", str(sess), "--issue", "2")
expect("a record with nothing new in its transcript records nothing more for the others", all(r.get("agent") != "implementer" for r in rows()[len(r1) + len(r2) + len(r3) + len(r4):]), d)

# --- C10, C14, C15: report --by agent ----------------------------------------------------------------------------------
with (proj / ".specitout" / "costs.jsonl").open("a") as f:
    f.write(json.dumps({"date": "2025-12-01", "session": "old", "harness": "claude", "issue": None, "requirements": [], "task": "unmarked",
                        "model": "claude-test", "tokens": {"input": 0, "output": 3, "cache_read": 0, "cache_write": 0, "requests": 1}}) + "\n")
code, d = cost("report", "--by", "agent")
tab = {r["key"]: r for r in d.get("rows", [])}
expect("report --by agent totals per agent type, a record without one under (none)",
       tab.get("(none)", {}).get("output") == 3 and tab.get("implementer", {}).get("output") == 59 and tab.get("auditor", {}).get("output") == 43, d)
code, d = cost("report", "--by", "model")
expect("report --by model sorts largest first", d["rows"][0]["key"] == "claude-test", d)
code, d = cost("report", "--by", "agent", "--page")
expect("--page writes index.md", (proj / ".specitout" / "index.md").exists(), d)

print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
