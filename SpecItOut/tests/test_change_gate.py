#!/usr/bin/env python3
"""The approval gate of `sio change apply`: each tier with a pending record or a new item brings its own review
policy, the strictest wins, and what cannot be told counts as required (R-LIFE-012 C2, C3; TC-2).

    python3 tests/test_change_gate.py

Builds small document trees in a temporary directory; the issue client and the documents are not needed.
"""
import importlib.util, json, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("lifecycle", ROOT / "scripts" / "lifecycle.py")
lc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lc)
TMP = Path(tempfile.mkdtemp())
fails = 0


def expect(name, cond, res=None):
    global fails
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else f"  -> {res}"))
    fails += 0 if cond else 1


def tree(name, pending=(), new=(), stray=False):
    """A consolidated project with items under definition/, design/ and spec/: `pending` tiers hold a pending
    record, `new` tiers a draft item; `stray` adds a pending record outside every tier's source."""
    root = TMP / name
    src = {"definition": "definition", "design": "design", "specification": "spec"}
    for t, d in src.items():
        item = root / d / "items" / f"X-{t[:3]}-1"
        item.mkdir(parents=True)
        (item / "requirement.md").write_text("---\nid: X\nstatus: active\n---\n\nC1: x\n")
        (item / "CR-1.md").write_text("---\nversion: 1.0.0\n---\n")
        if t in pending:
            (item / "CR-2.md").write_text("---\nid: CR-2\nversion: pending\n---\n")
        if t in new:
            n = root / d / "items" / f"X-{t[:3]}-2"
            n.mkdir()
            (n / "requirement.md").write_text("---\nid: Y\nstatus: draft\n---\n\nC1: y\n")
    if stray:
        (root / "other").mkdir()
        (root / "other" / "CR-1.md").write_text("---\nversion: pending\n---\n")
    tiers = {t: {"repository": str(root), "source": d + "/"} for t, d in src.items()}
    return root, tiers


def gate(review, **kw):
    root, tiers = tree(kw.pop("name"), **kw)
    return lc.change_gate({"kind": ["consolidated"], "tiers": tiers, "review": review})


std = {"preset": "standard", "specify": "auto"}
expect("a definition change under standard/specify:auto is required", gate(std, name="a", pending=["definition"]) == "required")
expect("a specification change under it is auto", gate(std, name="b", pending=["specification"]) == "auto")
expect("a new specification item counts as pending", gate(std, name="c", new=["specification"]) == "auto")
expect("full-automatic with define:required: a definition change is required",
       gate({"preset": "full-automatic", "define": "required"}, name="d", pending=["definition"]) == "required")
expect("full-automatic with define:required: a specification change is auto",
       gate({"preset": "full-automatic", "define": "required"}, name="e", pending=["specification"]) == "auto")
expect("a change holding both tiers takes the stricter gate",
       gate({"preset": "full-automatic", "define": "required"}, name="f", pending=["definition", "specification"]) == "required")
expect("the design key governs the design tier",
       gate({"preset": "standard", "design": "none", "default": "required"}, name="g", pending=["design"]) == "none")
expect("none and auto together: auto", gate({"preset": "standard", "define": "none", "specify": "auto"}, name="h",
                                           pending=["definition", "specification"]) == "auto")
expect("default applies to a tier with no key", gate({"preset": "standard", "default": "auto"}, name="i", pending=["design"]) == "auto")
expect("the preset applies without keys: standard is required", gate({"preset": "standard"}, name="j", pending=["specification"]) == "required")
expect("prototype and full-automatic presets are auto", gate({"preset": "prototype"}, name="k", pending=["specification"]) == "auto")
expect("an unknown value counts as required", gate({"preset": "full-automatic", "specify": "maybe"}, name="l", pending=["specification"]) == "required")
expect("a value that is not a string counts as required", gate({"preset": "full-automatic", "specify": ["auto"]}, name="m", pending=["specification"]) == "required")
expect("an unknown value in one tier makes a mixed change required",
       gate({"preset": "full-automatic", "define": "none", "specify": "AUTO"}, name="n", pending=["definition", "specification"]) == "required")
expect("a pending record outside every tier: the tier cannot be told, required",
       gate({"preset": "full-automatic"}, name="o", pending=["specification"], stray=True) == "required")
expect("nothing pending: required", gate({"preset": "full-automatic"}, name="p") == "required")

# through the command: a definition change under specify:auto is refused without `approved`, and nothing is released
proj = TMP / "cli"
root, tiers = tree("cli", pending=["definition"])
(root / ".specitout").mkdir()
(root / ".specitout" / "sdd.json").write_text(json.dumps({"project": "P", "kind": "specification", "forge": "none",
                                                          "tiers": tiers, "review": std}))
(root / ".specitout" / "docs.json").write_text("{}")
env = {**os.environ, "HOME": str(TMP / "home"), "SPECITOUT_ACTOR": "agent:claude", "GIT_AUTHOR_NAME": "t",
       "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
(TMP / "home" / ".claude").mkdir(parents=True)
for c in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "init"]):
    subprocess.run(["git", *c], cwd=root, env=env, capture_output=True)
subprocess.run([str(ROOT / "bin" / "sio"), "issues", "create", "--type", "revision", "--title", "t", "--body", "b"],
               cwd=root, env=env, capture_output=True)
r = subprocess.run([str(ROOT / "bin" / "sio"), "change", "apply", "1", "--summary", "s"],
                   cwd=root, capture_output=True, text=True, env=env)
expect("apply is refused for the unapproved definition change", r.returncode != 0 and "not approved" in (r.stderr + r.stdout), r.stderr + r.stdout)

# wording of the generated skill and the policies (R-LIFE-024 C16, R-ISSUE-008 C3, R-LIFE-012 C2)
skill = (ROOT / "skills" / "sdd-review-issues" / "SKILL.md").read_text()
expect("sdd-review-issues collects open issues at under-review", "`under-review`" in skill, skill[:300])
expect("issues-client says every issue opens at triage", "every issue opens at `triage`" in (ROOT / "policies" / "issues-client.md").read_text())
rp = (ROOT / "policies" / "review-policy.md").read_text()
expect("review-policy names define, design, specify and default", all(f"`{k}`" in rp for k in ("define", "design", "specify", "default")), rp[:400])
sys.exit(1 if fails else 0)
