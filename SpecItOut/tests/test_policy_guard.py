#!/usr/bin/env python3
"""Exercise the policy guard with the events Claude Code sends, against the example specification.

    python3 tests/test_policy_guard.py
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJ = next((p.resolve() for p in (Path(os.environ.get("SPECITOUT_EXAMPLES", "/nonexistent")) / "Specification",
                                     ROOT.parent / "Specification", ROOT.parent.parent / "Proposals" / "NewFormats" / "Specification")
             if p.exists()), ROOT.parent / "Specification")
DATA = tempfile.mkdtemp()
fails = 0


def hook(event, **ev):
    ev.setdefault("session_id", "s1"); ev.setdefault("cwd", str(PROJ))
    r = subprocess.run([sys.executable, str(ROOT / "scripts/policy.py"), "hook", event], input=json.dumps(ev),
                       capture_output=True, text=True, env={**os.environ, "CLAUDE_PLUGIN_DATA": DATA})
    out = r.stdout.strip()
    return json.loads(out) if out else {}


def denied(res):
    return (res.get("hookSpecificOutput") or {}).get("permissionDecision") == "deny"


def expect(name, cond, res=None):
    global fails
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else f"  -> {res}"))
    fails += 0 if cond else 1


bash = lambda cmd, **k: hook("pre-tool", tool_name="Bash", tool_input={"command": cmd}, **k)
edit = lambda rel, **k: hook("pre-tool", tool_name="Edit", tool_input={"file_path": str(PROJ / rel)}, **k)
loaded = lambda cmd, **k: hook("post-tool", tool_name="Bash", tool_input={"command": cmd}, tool_response={}, **k)

r = bash('sio issues comment 1 --body x'); expect("governed command denied until its policy loads", denied(r) and "issues-client" in str(r), r)
loaded("sio-policy need issues-client")
r = bash('sio issues comment 1 --body x'); expect("allowed once loaded", not denied(r), r)
r = bash("sio-policy need issues-client"); expect("repeated need refused (no second copy in context)", denied(r) and "Already" in str(r), r)
r = bash('sio issues comment 1 --body x', agent_id="sub1"); expect("a subagent does not inherit the parent's policies", denied(r), r)
r = bash("ls -la"); expect("ungoverned command passes", not denied(r), r)
r = bash("pip install requests"); expect("dependency install needs the dependencies policy", denied(r) and "dependencies" in str(r), r)
r = edit("docs/app/workspaces.md"); expect("generated docs refused", denied(r) and "generated" in str(r), r)
r = edit("spec/requirements/R-WS-001/CR-1.md"); expect("change history refused", denied(r) and "history" in str(r), r)
r = edit("spec/requirements/R-WS-001/requirement.md"); expect("released item outside a draft refused", denied(r) and "sio-docs draft" in str(r), r)
r = edit("spec/requirements/R-WS-001/.draft/requirement.md"); expect("draft edit needs format and change policies", denied(r) and "spec-format" in str(r) and "change-control" in str(r), r)
loaded("sio-policy need spec-format change-control")
r = edit("spec/requirements/R-WS-001/.draft/requirement.md"); expect("draft edit allowed once loaded", not denied(r), r)
r = edit("spec/requirements/R-VAULT-041/model/M-VAULT-4/.draft/entity.md"); expect("scoped model draft needs the architecture policy", denied(r) and "architecture" in str(r), r)
hook("session-start", source="compact")
r = bash('sio issues comment 1 --body x'); expect("compaction clears what the context held", denied(r), r)
r = bash('sio issues comment 1 --body x', cwd="/tmp"); expect("outside a SpecItOut project the guard is silent", not denied(r), r)
r = hook("session-start", source="startup"); expect("session start names the topics", "Topics:" in json.dumps(r), r)
# Host-neutral interface (Qwen Code, OpenCode and other hosts call these directly)
cli = lambda *a: subprocess.run([sys.executable, str(ROOT / "scripts/policy.py"), *a], capture_output=True, text=True,
                                cwd=PROJ, env={**os.environ, "CLAUDE_PLUGIN_DATA": DATA})
r = cli("guard", "--bash", 'sio issues comment 1 --body x', "--session", "h1"); expect("guard refuses with exit 3", r.returncode == 3 and '"deny"' in r.stdout, r.stdout)
r = cli("need", "issues-client", "--session", "h1"); expect("need --session prints the policy", "[POLICY issues-client]" in r.stdout, r.stdout[:80])
r = cli("need", "issues-client", "--session", "h1"); expect("need --session de-duplicates", "already in this context" in r.stdout and "# Issues: the" not in r.stdout, r.stdout[:80])
r = cli("guard", "--bash", 'sio issues comment 1 --body x', "--session", "h1"); expect("guard allows once loaded, exit 0", r.returncode == 0, r.stdout)
r = cli("guard", "--bash", 'sio issues comment 1 --body x', "--session", "h1", "--agent", "a2"); expect("guard keeps agents apart", r.returncode == 3, r.stdout)
r = cli("start", "--session", "h1", "--source", "compact"); expect("start prints the topics", "Topics:" in r.stdout, r.stdout[:80])
r = cli("guard", "--bash", 'sio issues comment 1 --body x', "--session", "h1"); expect("start --source compact clears the context", r.returncode == 3, r.stdout)
# Other hosts' tool names (Qwen Code: run_shell_command, write_file; OpenCode: shell, edit with filePath)
r = cli("guard", "--bash", "x", "--session", "h2")  # warm-up: nothing loaded for h2
import importlib.util as _iu
_spec = _iu.spec_from_file_location("policy", ROOT / "scripts/policy.py"); _pol = _iu.module_from_spec(_spec); _spec.loader.exec_module(_pol)
expect("qwen shell is guarded", _pol.decide({"cwd": str(PROJ), "session_id": "h2", "tool_name": "run_shell_command",
       "tool_input": {"command": 'sio issues comment 1 --body x'}}) is not None)
expect("opencode edit of docs/ is refused", "generated" in (_pol.decide({"cwd": str(PROJ), "session_id": "h2", "tool_name": "edit",
       "tool_input": {"filePath": str(PROJ / "docs/index.md")}}) or ""))
expect("qwen write_file of docs/ is refused", _pol.decide({"cwd": str(PROJ), "session_id": "h2", "tool_name": "write_file",
       "tool_input": {"file_path": str(PROJ / "docs/index.md")}}) is not None)
expect("ledger files are refused", "ledger" in (_pol.decide({"cwd": str(PROJ), "session_id": "h2", "tool_name": "Edit",
       "tool_input": {"file_path": str(PROJ / "site/ledger/R-WS-001.md")}}) or ""))
# Implementation profiles: a project whose manifest names impl-* topics needs them before a source edit
_impl = Path(DATA) / "implproj"; (_impl / ".specitout").mkdir(parents=True, exist_ok=True)
(_impl / ".specitout" / "sdd.json").write_text(json.dumps({"kind": "implementation", "implementation": {"profiles": ["impl-common", "impl-macos"]}}))
_r = _pol.decide({"cwd": str(_impl), "session_id": "p1", "tool_name": "Edit", "tool_input": {"file_path": str(_impl / "Sources/App/App.swift")}}) or ""
expect("source edit needs the project's profiles", "impl-common" in _r and "impl-macos" in _r, _r[:120])
expect("README edit is exempt from profiles", _pol.decide({"cwd": str(_impl), "session_id": "p1", "tool_name": "Edit", "tool_input": {"file_path": str(_impl / "README.md")}}) is None)
cli("record", "--bash", "sio-policy need issues-client", "--session", "h3")
r = cli("guard", "--bash", 'sio issues comment 1 --body x', "--session", "h3"); expect("record marks a completed need (OpenCode path)", r.returncode == 0, r.stdout)
print(f"{'all passed' if not fails else f'{fails} failed'}")
sys.exit(1 if fails else 0)
