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

# ---------------------------------------------------------------------------
# Issue 8: a policy load covers only itself (R-PLUG-016 TC-3), profiles by one name (R-PLUG-015 TC-3), tier folders
# ask for no profile (R-PLUG-017 TC-3), compaction inside a subagent and the model rule (R-PLUG-018 TC-3), the
# audit of governed commands (R-PLUG-019 TC-2), the cost and forge topics (R-LIFE-028 TC-2)
# ---------------------------------------------------------------------------
import shutil, time, datetime
TMP = Path(tempfile.mkdtemp())


def project(name, sdd=None, docs=None):
    p = TMP / name; (p / ".specitout").mkdir(parents=True)
    (p / ".specitout" / "sdd.json").write_text(json.dumps(sdd or {"kind": "implementation"}))
    if docs:
        (p / ".specitout" / "docs.json").write_text(json.dumps(docs))
    return p


def ghook(event, proj, env=None, **ev):
    ev.setdefault("session_id", "g1"); ev["cwd"] = str(proj)
    r = subprocess.run([sys.executable, str(ROOT / "scripts/policy.py"), "hook", event], input=json.dumps(ev),
                       capture_output=True, text=True, env={**os.environ, "CLAUDE_PLUGIN_DATA": DATA, **(env or {})})
    out = r.stdout.strip()
    return json.loads(out) if out else {}


P8 = project("p8")
gbash = lambda cmd, **k: ghook("pre-tool", P8, tool_name="Bash", tool_input={"command": cmd}, **k)
gloaded = lambda cmd, **k: ghook("post-tool", P8, tool_name="Bash", tool_input={"command": cmd}, tool_response={}, **k)

# R-PLUG-016 C3, C8, R-PLUG-018 C2: only a simple command that is itself a load is exempt, and only such a command marks
gov = 'sio issues comment 1 --body x'
r = gbash(f"sio-policy need dependencies; {gov}", session_id="b1")
expect("a load of another topic does not cover the rest of the line", denied(r) and "issues-client" in str(r) and "on its own" not in str(r), r)
r = gbash(f"sio-policy need issues-client && {gov}", session_id="b1")
expect("a line that loads a topic and runs a command it governs is refused: load on its own", denied(r) and "on its own" in str(r), r)
r = gbash("export PATH=/x:$PATH; sio-policy need issues-client | head -50", session_id="b1")
expect("a load piped to head, after an export, is allowed", not denied(r), r)
r = gbash('sio issues comment 1 --body "run sio-policy need issues-client"', session_id="b1")
expect("quoted text mentioning a load does not exempt its command", denied(r) and "issues-client" in str(r), r)
gloaded('echo "sio-policy need issues-client"', session_id="b1")
expect("quoted text mentioning a load marks nothing", denied(gbash(gov, session_id="b1")))
gloaded("cd /tmp; sio-policy need issues-client | head -3", session_id="b1")
expect("a simple command that is a load marks, whatever else the line holds", not denied(gbash(gov, session_id="b1")))
r = gbash("export X=1; sio-policy need issues-client", session_id="b1")
expect("a repeated need after an export is refused", denied(r) and "Already" in str(r), r)
r = gbash("sio-policy show issues-client", session_id="b1")
expect("show is never refused as a repeat", not denied(r), r)

# R-PLUG-015 C7: `profiles` stands for the manifest's implementation profiles
PR = project("prof", {"kind": "implementation", "implementation": {"profiles": ["impl-common", "impl-headless"]}})
cli_in = lambda proj, *a: subprocess.run([sys.executable, str(ROOT / "scripts/policy.py"), *a], capture_output=True, text=True,
                                          cwd=proj, env={**os.environ, "CLAUDE_PLUGIN_DATA": DATA})
r = cli_in(PR, "show", "profiles")
expect("show profiles prints both profiles", r.returncode == 0 and "[POLICY impl-common]" in r.stdout and "[POLICY impl-headless]" in r.stdout, r.stdout[:80])
r = cli_in(P8, "show", "profiles")
expect("show profiles prints nothing without profiles and exits 0", r.returncode == 0 and r.stdout == "" and r.stderr == "", (r.stdout, r.stderr))
ghook("post-tool", PR, session_id="pr1", tool_name="Bash", tool_input={"command": "sio-policy show profiles"}, tool_response={})
r = ghook("pre-tool", PR, session_id="pr1", tool_name="Edit", tool_input={"file_path": str(PR / "src/x.py")})
expect("the post-tool hook marks every profile", not denied(r), r)
r = ghook("pre-tool", PR, session_id="pr2", tool_name="Edit", tool_input={"file_path": str(PR / "src/x.py")})
expect("an unmarked context is asked for the profiles", denied(r) and "impl-common" in str(r) and "impl-headless" in str(r), r)
r = cli_in(PR, "need", "profiles", "--session", "pr3")
r2 = cli_in(PR, "need", "impl-headless", "--session", "pr3")
expect("need profiles --session marks the profiles", "already in this context" in r2.stdout, r2.stdout[:80])

# R-PLUG-017 C6: a tier folder of docs.json asks for no impl-* profile
TIERS = project("tiers", {"kind": "implementation", "implementation": {"profiles": ["impl-common"]}},
                {"docs": "docs", "tiers": {"design": {"source": "design", "docs_prefix": "design/"}}})
r = ghook("pre-tool", TIERS, session_id="t1", tool_name="Edit", tool_input={"file_path": str(TIERS / "design/narrative/x.md")})
expect("an edit in a tier folder names no impl-* topic", "impl-" not in str(r), r)
r = ghook("pre-tool", TIERS, session_id="t1", tool_name="Edit", tool_input={"file_path": str(TIERS / "src/x.py")})
expect("an edit of source names the profiles", denied(r) and "impl-common" in str(r), r)

# R-PLUG-018 C9, C3, C6, C10: compaction inside a subagent, session start and the model rule
iso = lambda t: datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
TR = TMP / "transcripts"; (TR / "main" / "subagents").mkdir(parents=True)
main_t, sub_t = TR / "main.jsonl", TR / "main" / "subagents" / "agent-a1.jsonl"
main_t.write_text('{"type":"user"}\n'); sub_t.write_text('{"type":"user"}\n{"type":"assistant"}\n')
sub = lambda cmd, **k: ghook("pre-tool", P8, session_id="c1", agent_id="a1", transcript_path=str(main_t),
                             tool_name="Bash", tool_input={"command": cmd}, **k)
ghook("post-tool", P8, session_id="c1", agent_id="a1", transcript_path=str(main_t), tool_name="Bash",
      tool_input={"command": "sio-policy show issues-client"}, tool_response={})
expect("a subagent's marks hold without a compaction", not denied(sub(gov)))
time.sleep(0.05)
with open(sub_t, "a") as f:    # the marker text inside quoted tool output is not a record
    f.write(json.dumps({"type": "user", "message": {"content": '{"type":"system","subtype":"compact_boundary","timestamp":"%s"} compact_boundary' % iso(time.time() + 100)}}) + "\n")
expect("compact_boundary inside quoted output changes nothing", not denied(sub(gov)))
with open(sub_t, "a") as f:
    f.write(json.dumps({"type": "system", "subtype": "compact_boundary", "timestamp": iso(time.time())}) + "\n")
r = sub(gov); expect("a mark older than the subagent's compact_boundary no longer counts", denied(r) and "issues-client" in str(r), r)
r = sub("sio-policy need issues-client"); expect("need is allowed again after the compaction", not denied(r), r)
time.sleep(0.05)
ghook("post-tool", P8, session_id="c1", agent_id="a1", transcript_path=str(main_t), tool_name="Bash",
      tool_input={"command": "sio-policy need issues-client"}, tool_response={})
expect("after the reload the command is allowed", not denied(sub(gov)))
r = ghook("pre-tool", P8, session_id="c1", agent_id="a1", transcript_path=str(TR / "missing.jsonl"), tool_name="Bash", tool_input={"command": gov})
expect("a missing transcript leaves the marks valid", not denied(r), r)
r = ghook("pre-tool", P8, session_id="c1", agent_id="a1", transcript_path=str(sub_t), tool_name="Bash", tool_input={"command": gov})
expect("transcript_path may be the subagent's own file", not denied(r), r)
gloaded("sio-policy show issues-client", session_id="c1")
ghook("session-start", P8, session_id="c1", source="compact")
expect("a session start with source compact drops main's marks", denied(gbash(gov, session_id="c1")))
expect("and keeps a subagent's", not denied(ghook("pre-tool", P8, session_id="c1", agent_id="a1", tool_name="Bash", tool_input={"command": gov})))
ghook("session-start", P8, session_id="c1", source="clear")
expect("a session start with source clear drops the subagent's too", denied(ghook("pre-tool", P8, session_id="c1", agent_id="a1", tool_name="Bash", tool_input={"command": gov})))
# one guard call on a 100 MB transcript stays under one second
big = TR / "big.jsonl"; (TR / "big" / "subagents").mkdir(parents=True); bigsub = TR / "big" / "subagents" / "agent-a1.jsonl"
line = (json.dumps({"type": "assistant", "message": {"content": "x" * 990}}) + "\n").encode()
with open(bigsub, "wb") as f:
    for _ in range(10_000):
        f.write(line * 10)                       # 100 MB, no boundary: the whole file is searched
big.write_text("{}\n")
ghook("post-tool", P8, session_id="c2", agent_id="a1", transcript_path=str(big), tool_name="Bash", tool_input={"command": "sio-policy show issues-client"}, tool_response={})
t0 = time.time()
r = ghook("pre-tool", P8, session_id="c2", agent_id="a1", transcript_path=str(big), tool_name="Bash", tool_input={"command": gov})
dt_ = time.time() - t0
expect(f"one guard call on a 100 MB transcript takes {dt_:.2f} s (under 1 s)", not denied(r) and dt_ < 1.0, (r, dt_))
bigsub.unlink(); big.unlink()
# the model rule at session start
HOME1, HOME0 = TMP / "home1", TMP / "home0"
(HOME1 / ".claude").mkdir(parents=True); (HOME1 / ".claude" / "specitout.json").write_text(json.dumps({"models": {"implementer": "sonnet"}}))
HOME0.mkdir()
r = ghook("session-start", P8, session_id="m1", source="startup", env={"HOME": str(HOME1)})
expect("the start text names a configured model override", "implementer=sonnet" in json.dumps(r), r)
r = ghook("session-start", P8, session_id="m1", source="startup", env={"HOME": str(HOME0)})
expect("the start text says there are no overrides", "No model overrides" in json.dumps(r) and "own default" in json.dumps(r), r)
r = ghook("session-start", TMP, session_id="m1", source="startup", env={"HOME": str(HOME1)})
expect("outside a project the start gives nothing", r == {}, r)
expect("the start text no longer asks for a delegate model lookup", "delegate model" not in json.dumps(ghook("session-start", P8, session_id="m1", env={"HOME": str(HOME1)})))

# R-PLUG-019 C8 (TC-2): a governed command used as an instruction without its topic
AUD = TMP / "aud"; (AUD / "scripts").mkdir(parents=True); (AUD / "agents").mkdir()
shutil.copy(ROOT / "scripts/policy.py", AUD / "scripts"); (AUD / "policies").mkdir()
_topics = {t: d for t, d in json.loads((ROOT / "policies/registry.json").read_text())["topics"].items() if t in ("agent-contract", "cost")}
for _d in _topics.values():
    shutil.copy(ROOT / "policies" / _d["file"], AUD / "policies")
(AUD / "policies" / "registry.json").write_text(json.dumps({"topics": _topics}))
(AUD / "agents" / "x.md").write_text("Start: `sio-cost mark implement --issue 1`.\n\n## First: load your policies\n\nRun `sio-policy show agent-contract` first.\n")
audit = lambda: subprocess.run([sys.executable, str(AUD / "scripts/policy.py"), "audit"], capture_output=True, text=True)
r = audit()
expect("the audit reports a governed command whose topic is not requested, naming file, command and topic",
       r.returncode == 1 and "agents/x.md" in r.stdout and "sio-cost mark" in r.stdout and "cost" in r.stdout, r.stdout[-300:])
(AUD / "agents" / "x.md").write_text("Start: `sio-cost mark implement --issue 1`.\n\nRun `sio-policy show agent-contract cost profiles` first.\n")
r = audit(); expect("the audit prints OK once the topic is requested (and `profiles` is a known name)", r.returncode == 0 and "OK" in r.stdout, r.stdout[-300:])

# R-LIFE-028 C8: the topics cost and forge hold their rules; delegation and issues-client refer to them
shown = lambda *t: cli("show", *t).stdout
expect("show cost prints the marking and recording rules", "sio-cost mark" in shown("cost") and "sio-cost record" in shown("cost"))
expect("show forge prints choosing and sync", "Choosing the forge" in shown("forge") and "Forge sync" in shown("forge"))
expect("delegation and issues-client no longer hold them", "sio-cost mark" not in shown("delegation") and "forge_undecided" not in shown("issues-client")
       and "policy `cost`" in shown("delegation") and "policy `forge`" in shown("issues-client"))
for cmd, topic in (("sio-cost mark x", "cost"), ("sio issues sync", "forge"), ("sio issues migrate --to github", "forge"), ("sio issues forge", "forge")):
    r = gbash(cmd, session_id="f1"); expect(f"`{cmd}` is governed by {topic}", denied(r) and topic in str(r), r)
expect("the audit finds no sentence stated twice", "stated twice" not in subprocess.run([sys.executable, str(ROOT / "scripts/policy.py"), "audit"], capture_output=True, text=True).stdout)

shutil.rmtree(TMP, ignore_errors=True); shutil.rmtree(DATA, ignore_errors=True)
print(f"{'all passed' if not fails else f'{fails} failed'}")
sys.exit(1 if fails else 0)
