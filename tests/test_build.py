#!/usr/bin/env python3
"""build.py helpers on scratch folders: a plugin plus shared/ assemble into a staging folder (shared README
not shipped, registry merged with `extend`), a file in both homes is refused, an own topic named like a shared
one is refused, strip() removes tests, build scripts and caches, and same_tree() compares bytes and exec bits.
Run by build.py before anything is staged. Also: the model, effort and context cap of every agent and the front
matter of the forked skills, against the tables of R-LIFE-024, R-VIBE-024, R-PLUG-008 and R-PLUG-009."""
import importlib.util
import json
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build  # noqa: E402

tmp = Path(tempfile.mkdtemp())
fails = 0


def expect(name, ok, detail=""):
    global fails
    if not ok:
        fails += 1
        print(f"FAIL {name}: {detail}")


sh, src = tmp / "shared", tmp / "Plug"
for d in (sh / "policies", sh / "bin", src / "policies", src / "tests", src / "scripts", src / "__pycache__"):
    d.mkdir(parents=True)
(sh / "README.md").write_text("not shipped\n")
(sh / "bin" / "tool").write_text("#!/bin/sh\n")
(sh / "bin" / "tool").chmod(0o755)
(sh / "policies" / "common.md").write_text("# common\n")
(sh / "policies" / "registry.json").write_text(json.dumps({"version": 1, "topics": {
    "common": {"file": "common.md", "summary": "s", "paths": ["a/"]}}}))
(src / "policies" / "own.md").write_text("# own\n")
(src / "policies" / "registry.json").write_text(json.dumps({"_comment": "c", "version": 1,
    "extend": {"common": {"paths": ["b/"]}}, "topics": {"own": {"file": "own.md", "summary": "o"}}}))
(src / "tests" / "test_x.py").write_text("")
(src / "scripts" / "build_plug.py").write_text("")
(src / "scripts" / "keep.py").write_text("")
(src / "__pycache__" / "x.pyc").write_text("")

out = tmp / "stage"
build.assemble("plug", src, True, out, shared=sh)
expect("own and shared files are staged", (out / "bin" / "tool").exists() and (out / "policies" / "own.md").exists()
       and (out / "policies" / "common.md").exists())
expect("shared README is not shipped", not (out / "README.md").exists())
expect("caches are not staged", not (out / "__pycache__").exists())
expect("exec bit kept", os.access(out / "bin" / "tool", os.X_OK))
reg = json.loads((out / "policies" / "registry.json").read_text())
expect("registry merged with origins and extend",
       reg["topics"]["common"]["origin"] == "shared" and reg["topics"]["own"]["origin"] == "plug"
       and reg["topics"]["common"]["paths"] == ["a/", "b/"], reg)
expect("source registry untouched", "origin" not in json.loads((src / "policies" / "registry.json").read_text())["topics"]["own"])

build.strip(out)
expect("strip removes tests and build scripts, keeps other scripts",
       not (out / "tests").exists() and not (out / "scripts" / "build_plug.py").exists() and (out / "scripts" / "keep.py").exists())

copy = tmp / "copy"
build.assemble("plug", src, True, copy, shared=sh)
build.strip(copy)
expect("same_tree: identical builds match", build.same_tree(out, copy))
(copy / "bin" / "tool").chmod(0o644)
expect("same_tree: an exec-bit change differs", not build.same_tree(out, copy))

# R-PLUG-003 C6, C7: passages for one plugin
(sh / "policies" / "split.md").write_text("all\n<!-- only: specitout -->\nS-only\n<!-- /only -->\n<!-- only: vibeitout -->\n"
                                         "V-only with sio-docs\n<!-- /only -->\nend\n")
for who, keep, drop in (("specitout", "S-only", "V-only"), ("vibeitout", "V-only", "S-only")):
    st = tmp / f"split-{who}"
    build.assemble(who, src, True, st, shared=sh)
    t = (st / "policies" / "split.md").read_text()
    expect(f"{who} gets only its own passage, no marker line",
           keep in t and drop not in t and "only:" not in t and "<!-- /only -->" not in t and t.startswith("all\n") and t.endswith("end\n"), t)
expect("a passage's command names are renamed too", "vio-docs" in (tmp / "split-vibeitout" / "policies" / "split.md").read_text())
for what, text, word in (("an unknown name", "<!-- only: other -->\nx\n<!-- /only -->\n", "other"),
                         ("a nested passage", "<!-- only: specitout -->\n<!-- only: vibeitout -->\n<!-- /only -->\n<!-- /only -->\n", "inside"),
                         ("an unclosed passage", "<!-- only: specitout -->\nx\n", "never closed"),
                         ("a stray closing marker", "x\n<!-- /only -->\n", "without")):
    (sh / "policies" / "split.md").write_text(text)
    try:
        build.assemble("specitout", src, True, tmp / "split-bad", shared=sh)
        expect(f"{what} fails staging", False)
    except ValueError as e:
        expect(f"{what} fails staging, naming the file", "policies/split.md" in str(e) and word in str(e), str(e))
(sh / "policies" / "split.md").unlink()

(src / "bin").mkdir()
(src / "bin" / "tool").write_text("own copy\n")
try:
    build.assemble("plug", src, True, tmp / "stage2", shared=sh)
    expect("a file in both homes is refused", False)
except ValueError as e:
    expect("a file in both homes is refused", "bin/tool" in str(e), str(e))
(src / "bin" / "tool").unlink()

r = json.loads((src / "policies" / "registry.json").read_text())
r["topics"]["common"] = {"file": "x.md", "summary": "clash"}
(src / "policies" / "registry.json").write_text(json.dumps(r))
try:
    build.assemble("plug", src, True, tmp / "stage3", shared=sh)
    expect("an own topic named like a shared one is refused", False)
except ValueError as e:
    expect("an own topic named like a shared one is refused", "common" in str(e), str(e))

build.assemble("solo", src, False, tmp / "stage4", shared=sh)
expect("a plugin without shared/ gets none of it", not (tmp / "stage4" / "bin" / "tool").exists())

# ---------------------------------------------------------------------------
# Agents and skills: model, effort, context cap (R-PLUG-008/009 TC-2, R-LIFE-024/R-VIBE-024 TC-3)
# ---------------------------------------------------------------------------
REPO = Path(__file__).resolve().parent.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, REPO / path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fm(text):
    """Flat front matter of a generated file: {key: value}, nested blocks skipped."""
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    return dict(re.findall(r"^([A-Za-z-]+):[ \t]*(.*)$", m.group(1), re.M)) if m else {}


plug = load("build_plugin", "SpecItOut/scripts/build_plugin.py")
vibe = load("build_vibeitout", "VibeItOut/scripts/build_vibeitout.py")
sio_skills = load("sio_skills", "SpecItOut/src/skills.py")
vibe_skills = load("vibe_skills", "VibeItOut/src/skills.py")

for label, mod, regpath in (("SpecItOut", plug, "SpecItOut/src/agents/registry.json"),
                            ("VibeItOut", vibe, "VibeItOut/src/agents/registry.json")):
    reg = {a["name"]: a for a in json.loads((REPO / regpath).read_text())["agents"]}
    gen = mod.gen_agents("9.9.9")
    for n, a in reg.items():
        f = fm(gen[n])
        expect(f"{label} {n}: model and effort in the front matter",
               f.get("model") == a["model"] and f.get("effort") == a.get("effort") and a.get("effort"),
               f"{f.get('model')}/{f.get('effort')} vs {a['model']}/{a.get('effort')}")
        expect(f"{label} {n}: autoCompactWindow exactly when the registry gives it",
               f.get("autoCompactWindow") == (str(a["autoCompactWindow"]) if "autoCompactWindow" in a else None),
               f.get("autoCompactWindow"))
    expect(f"{label}: the agent check passes on the generated agents", mod.check_agents(gen) == [], mod.check_agents(gen))
    some = next(iter(gen))
    for what, old, new, word in (("an unknown model", r"^model: .*$", "model: gpt", "model"),
                                 ("an unknown effort", r"^effort: .*$", "effort: extreme", "effort"),
                                 ("a missing effort", r"^effort: .*\n", "", "effort"),
                                 ("a window of 99999", r"^(autoCompactWindow|model): .*$", "autoCompactWindow: 99999", "autoCompactWindow")):
        bad = dict(gen)
        bad[some] = re.sub(old, new, gen[some], count=1, flags=re.M)
        if what == "a window of 99999":
            bad[some] = re.sub(r"^model: .*$", "model: opus\nautoCompactWindow: 99999", gen[some], count=1, flags=re.M)
        errs = mod.check_agents(bad)
        expect(f"{label}: the agent check reports {what}", any(some in e and word in e for e in errs), errs)


def rows(spec):
    return {n: (m, e) for m, e, names in spec for n in names.split()}


def agent_table(regpath):
    return {a["name"]: (a["model"], a.get("effort"), a.get("autoCompactWindow"))
            for a in json.loads((REPO / regpath).read_text())["agents"]}


# R-LIFE-024 C8-C11
want = rows([("opus", "high", "definition-author definition-reviewer prototype-analyst ux-designer ux-reviewer verdict-drafter "
                              "architecture-author architecture-reviewer spec-author spec-reviewer issue-reviewer challenger"),
             ("sonnet", "medium", "ingest-analyst researcher design-triager queue-analyst implementer tester release-scribe issue-sync-resolver"),
             ("haiku", "low", "spec-reader review-packer"), ("haiku", "medium", "test-planner project-initializer")])
have = agent_table("SpecItOut/src/agents/registry.json")
expect("R-LIFE-024 C8-C10: every agent's model and effort", {n: v[:2] for n, v in have.items()} == want,
       {n: (have.get(n), want.get(n)) for n in set(have) | set(want) if have.get(n, (0, 0))[:2] != want.get(n)})
expect("R-LIFE-024 C11: only implementer has a window, 160000",
       {n: v[2] for n, v in have.items() if v[2]} == {"implementer": 160000}, have["implementer"])
# R-VIBE-024 C5, C9
have = agent_table("VibeItOut/src/agents/registry.json")
want = {"prototype-planner": ("opus", "high", None), "prototype-implementer": ("opus", "medium", 160000)}
want.update({n: ("sonnet", "medium", None) for n in have if n.endswith("-auditor")})
expect("R-VIBE-024 C5, C9: models, efforts and the implementer's window", have == want, have)

# R-VAULT-002 C12 (TC-4): SIO-Vault's own check refuses what it does not ship, and stamps its version into the agents
vault = load("build_sio_vault", "SIO-Vault/scripts/build_sio_vault.py")
vroot = tmp / "vault-plugin"
for d in ("skills/s", "agents", "policies", ".claude-plugin"):
    (vroot / d).mkdir(parents=True)
(vroot / ".claude-plugin" / "plugin.json").write_text(json.dumps({"version": "1.2.3"}))
(vroot / "skills" / "s" / "SKILL.md").write_text("run `sio-delegate which x`\n")
(vroot / "agents" / "a.md").write_text("---\nsio-vault:\n  plugin_version: 0.2.0\n---\ncite `agent-contract`, `vio-delegate`\n")
(vroot / "policies" / "p.md").write_text("see sio-policy\n")
vault.ROOT = vroot
found = vault.verify()
for what in ("sio-delegate", "vio-delegate", "agent-contract", "sio-policy", "plugin_version 0.2.0"):
    expect(f"SIO-Vault's check reports {what}", any(what in e for e in found), found)
vault.stamp()
expect("stamp sets the agents' plugin_version to the plugin's", "plugin_version: 1.2.3" in (vroot / "agents" / "a.md").read_text())
expect("after stamping only the references are left", not any("plugin_version" in e for e in vault.verify()), vault.verify())
vault.ROOT = REPO / "SIO-Vault"
expect("the shipped skills and agents name nothing SIO-Vault does not ship",
       [e for e in vault.verify() if "plugin_version" not in e] == [], vault.verify())

# SIO-Vault's agents are hand-written
for n, eff, model in (("vault-curator", "medium", "sonnet"), ("vault-librarian", "low", "haiku"), ("vault-scribe", "low", "haiku")):
    f = fm((REPO / "SIO-Vault" / "agents" / f"{n}.md").read_text())
    expect(f"SIO-Vault {n}: model {model}, effort {eff}", f.get("model") == model and f.get("effort") == eff, f)

# Skills: only the forked ones set a model (R-LIFE-024 C12, R-VIBE-024 C10)
for label, mod, forked in (("R-LIFE-024 C12", sio_skills, {"sdd-trace", "sdd-build"}),
                                ("R-VIBE-024 C10", vibe_skills, {"vibe-status"})):
    out = mod.render()
    for n, text in out.items():
        f = fm(text)
        expect(f"{label}: {n} front matter", f.get("name") == n and f.get("description")
               and (f.get("model"), f.get("effort"), f.get("context")) == (("haiku", "low", "fork") if n in forked else (None, None, None)), f)
        if n in forked:
            expect(f"{label}: {n} takes its subject from $ARGUMENTS", "$ARGUMENTS" in text)
    expect(f"{label}: the forked skills exist", forked <= set(out), forked - set(out))
expect("R-VIBE-024 C10: vibe-status asks for the versions last seen", "last seen" in vibe_skills.render()["vibe-status"])

# The routing rules apply only when no override is listed at session start
for label, text, agent, model in (("R-LIFE-024 C13", sio_skills.render()["sdd-review-issues"], "issue-reviewer", "sonnet"),
                                  ("R-VIBE-024 C8", vibe_skills.render()["vibe-run"], "prototype-implementer", "sonnet")):
    expect(f"{label}: the rule names the agent, `{model}` and the case of no listed override",
           agent in text and f"`{model}`" in text and "no override is listed" in text and "agent default" not in text, text)
expect("R-VIBE-024 C8: the routing detail is in policy vibe-queue",
       all(w in (REPO / "VibeItOut/policies/vibe-queue.md").read_text() for w in ("refactor", "complex", "no override")))
# R-LIFE-024 C2, R-VIBE-024 C3: no skill asks for a `delegate model` lookup before a spawn; it names the session start's list
for label, mod in (("R-LIFE-024 C2", sio_skills), ("R-VIBE-024 C3", vibe_skills)):
    out = mod.render()
    expect(f"{label}: no generated skill says to run delegate model", not any("delegate model" in t for t in out.values()))
    spawning = {n: t for n, t in out.items() if "\nAgents: " in t}
    expect(f"{label}: a skill naming an agent says to pass the override the session start lists, else none",
           spawning and all("the session start lists" in t and "as that agent's override, else none" in t for t in spawning.values()), list(spawning))
expect("the delegation policy does not ask for a model lookup", "delegate model" not in (REPO / "shared/policies/delegation.md").read_text())

print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
