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


def sd(*args, e=None, script="delegate.py"):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *args], capture_output=True, text=True,
                       cwd=tmp / "proj", env=e or env)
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

# Defaults (R-PLUG-020 C2, C7, C8; TC-3): an absent key takes the default, a configured null turns it off.
home2 = tmp / "home2"
(home2 / ".claude").mkdir(parents=True)
cfg2 = home2 / ".claude" / "specitout.json"
env2 = {**env, "HOME": str(home2)}
_, d = sd("which", "summarize", e=env2)
expect("absent summarize defaults to a haiku subagent", (d.get("how"), d.get("agent"), d.get("model"), d.get("source"))
       == ("subagent", "general-purpose", "haiku", "default"), d)
_, d = sd("which", "triage", e=env2); expect("no default: session, source null", d.get("how") == "session" and d.get("source") is None, d)
_, d = sd("list", e=env2)
expect("list gives the five defaults their models", {f: d[f]["delegate"]["model"] for f in d if d[f].get("source") == "default"}
       == {"summarize": "haiku", "commit-message": "haiku", "docs-page": "sonnet", "test-scaffold": "sonnet", "review-lint": "sonnet"}, d)
expect("list prints how and source for every function", all({"does", "delegate", "how", "source"} <= set(v) for v in d.values()) and len(d) == 13, d)
cfg2.write_text(json.dumps({"delegation": {"summarize": None, "docs-page": {"harness": "opencode", "model": "local/x"}}}))
_, d = sd("which", "summarize", e=env2)
expect("a configured null turns the default off", d.get("how") == "session" and d.get("source") == "config", d)
_, d = sd("which", "docs-page", e=env2)
expect("a configured delegate beats the default", d.get("how") == "external" and d.get("source") == "config", d)
_, d = sd("which", "commit-message", e=env2); expect("the other defaults stay", d.get("model") == "haiku" and d.get("source") == "default", d)
code, d = sd("run", "commit-message", "--prompt-file", "ask.md", e=env2)
expect("run for a default subagent says what to do and exits 0", code == 0 and d.get("how") == "subagent", d)

# Model overrides are aliases (R-LIFE-021 C3, C4; TC-2); null stays an explicit value
cfg2.write_text("{}")
code, d = sd("config", "set", "models.implementer", '"inherit"', e=env2, script="stages.py"); expect("inherit is refused", code == 1, d)
code, d = sd("config", "set", "models.implementer", '"claude-opus-5-5"', e=env2, script="stages.py"); expect("a full model id is refused", code == 1, d)
code, d = sd("config", "set", "models.implementer", '"opus"', e=env2, script="stages.py"); expect("an alias is accepted", code == 0 and d.get("after") == "opus", d)
code, d = sd("config", "set", "models.implementer", "null", e=env2, script="stages.py"); expect("null is accepted", code == 0 and d.get("after") is None, d)
code, d = sd("config", "set", "delegation.summarize", "null", "--apply", e=env2, script="stages.py")
expect("an explicit null is stored", json.loads(cfg2.read_text()).get("delegation") == {"summarize": None}, cfg2.read_text())
_, d = sd("config", "show", e=env2, script="stages.py")
expect("show lists every function; the null one is off", len(d["delegation"]) == 13 and d["delegation"]["summarize"] is None
       and d["delegation"]["commit-message"]["model"] == "haiku", d)
cfg2.write_text(json.dumps({"models": {"implementer": "claude-opus-5-5", "tester": "inherit", "researcher": "haiku"}}))
_, d = sd("config", "check", e=env2, script="stages.py")
probs = " ".join(d.get("problems", []))
expect("check reports a full id and inherit, not an alias", "models.implementer" in probs and "models.tester" in probs
       and "models.researcher" not in probs, d)
cfg2.write_text(json.dumps({"models": {"implementer": None}, "delegation": {"summarize": None}}))
_, d = sd("config", "check", e=env2, script="stages.py")
expect("check accepts nulls with defaults present", not any(("models." in p or "delegation." in p) for p in d.get("problems", [])), d)
_, d = sd("model", "implementer", e=env2); expect("a null model restores the agent default", d.get("source") == "agent default", d)
# --- R-PLUG-020 C7, R-LIFE-024: the delegation policy and sdd-implement agree with the shipped defaults (issue 7) -------------
import re
import importlib.util
spec = importlib.util.spec_from_file_location("delegate_mod", ROOT / "scripts" / "delegate.py")
dm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dm)
pol = (ROOT / "policies" / "delegation.md").read_text()
fpara = pol[pol.index("**Functions**"):pol.index("**Peer review**")]
missing = [f"{fn}:{v['model']}" for fn, v in dm.FN_DEFAULTS.items()
           if not re.search(r"\b" + v["model"] + r"\b[^.;]*`" + re.escape(fn) + "`", fpara.replace("\n", " "))]
expect("the policy names each shipped default function with the model delegate.FN_DEFAULTS gives it", not missing, missing)
alloc = pol[pol.index("**Model allocation.**"):pol.index("**Ad-hoc agents**")]
expect("setup is not listed on sonnet; triage that is not a bug runs issue-reviewer on sonnet", "setup" not in alloc.split("haiku for")[0]
       and "issue-reviewer" in alloc and "sdd-review-issues" in alloc, alloc)
expect("the ad-hoc agents paragraph says always pass model and end the agent", "inherit the session's model unless you pass one, so always pass `model`" in pol
       and "opus only for design, judgement, reverse engineering and hard debugging" in pol and "a long-lived agent re-reads its whole context on every step" in pol)
expect("functions: an agent without the Agent tool does the function itself", "An agent without the Agent tool does the function itself." in pol)
sk = next((ROOT / "skills" / "sdd-implement").glob("SKILL.md"), None)
txt = sk.read_text() if sk else ""
expect("sdd-implement mentions external and that the implementer cannot start agents",
       "`sio-delegate which docs-page` answers `external`" in txt and "it cannot start agents" in txt, txt[-600:])
print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
