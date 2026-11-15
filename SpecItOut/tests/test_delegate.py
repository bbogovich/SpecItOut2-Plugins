#!/usr/bin/env python3
"""sio-delegate: modes, model lookup, and the external-run convention (run → needs-input → answer → done),
with a stand-in harness that follows the contract. Isolated HOME and project in a temp dir."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
tmp = Path(tempfile.mkdtemp())
(tmp / "proj" / ".specitout").mkdir(parents=True)
(tmp / "home" / ".claude").mkdir(parents=True)
(tmp / "bin").mkdir()
(tmp / "home" / ".claude" / "specitout.json").write_text(json.dumps({
    "delegation": {"peer-review": {"harness": "opencode", "model": "local/test"}, "research": {"harness": "claude", "model": "sonnet"}},
    "models": {"implementer": "opus"}}))
fake = tmp / "bin" / "opencode"
fake.write_text("""#!/bin/sh
P="$4"; DIR=$(printf '%s' "$P" | grep -o '/[^ `]*/result.md' | head -1 | xargs dirname)
if printf '%s' "$P" | grep -q "## The answer"; then printf -- '---\\nstatus: done\\nsummary: reviewed\\n---\\n\\nok\\n' > "$DIR/result.md"
else printf 'Which version?\\n' > "$DIR/question.md"; printf -- '---\\nstatus: needs-input\\nsummary: need version\\n---\\n' > "$DIR/result.md"; fi
""")
fake.chmod(0o755)
env = {**os.environ, "HOME": str(tmp / "home"), "PATH": f"{tmp / 'bin'}:{os.environ['PATH']}"}
fails = 0


def sd(*args):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "delegate.py"), *args], capture_output=True, text=True,
                       cwd=tmp / "proj", env=env)
    try:
        return r.returncode, json.loads(r.stdout)
    except ValueError:
        return r.returncode, {"raw": r.stdout + r.stderr}


def expect(name, ok, detail=""):
    global fails
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f" — {detail}"))
    fails += 0 if ok else 1


_, d = sd("which", "triage"); expect("unset function runs in the session", d.get("how") == "session", d)
_, d = sd("which", "research"); expect("claude harness means a subagent on the model", d.get("how") == "subagent" and d.get("model") == "sonnet" and d.get("agent") == "researcher", d)
_, d = sd("model", "implementer"); expect("config overrides an agent's model", d.get("model") == "opus" and d.get("source") == "config", d)
(tmp / "proj" / "ask.md").write_text("Review the change.")
_, d = sd("run", "peer-review", "--prompt-file", "ask.md", "--background"); rid = d.get("id")
expect("background run returns an id", bool(rid), d)
_, d = sd("wait", rid, "--timeout", "30"); expect("a question ends the run in needs-input", d.get("state") == "needs-input" and d.get("question"), d)
prompt = (tmp / "proj" / ".specitout" / "delegations" / rid / "prompt.md").read_text()
expect("prompt carries the contract and the peer-review stance", "How to return your result" in prompt and "Peer review stance" in prompt)
(tmp / "proj" / "ans.md").write_text("Version 2")
_, d = sd("answer", rid, "--answer-file", "ans.md"); expect("answer resumes to done", d.get("state") == "done" and d.get("summary") == "reviewed", d)
lines = (tmp / "proj" / ".specitout" / "costs.jsonl").read_text().splitlines()
expect("each run records a cost line", len(lines) == 2 and json.loads(lines[-1])["task"] == "delegate:peer-review", lines)
expect("run folders are git-ignored", "delegations/" in (tmp / "proj" / ".specitout" / ".gitignore").read_text())
code, d = sd("answer", rid, "--answer-file", "ans.md"); expect("answering a finished run is refused", code == 2, d)
print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
