#!/usr/bin/env python3
"""Exercise the stage commands (scripts/stages.py and the lifecycle additions) on copies of the examples.

    python3 tests/test_stages.py        [SPECITOUT_EXAMPLES=<Proposals/NewFormats>]

Copies Definition, Specification and Implementation into a temporary directory, gives the implementation a
manifest whose upstream is the specification, and runs: items (add, result, regression, accept), correct
(file, status --release), release (check, record, tag), coverage, plan, config, source ingest, change drafts.
Nothing outside the temporary directory is written; HOME is pointed inside it for `sio config`.
"""
import json, os, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EX = Path(os.environ.get("SPECITOUT_EXAMPLES") or ROOT.parent.parent / "Proposals" / "NewFormats")
SIO = str(ROOT / "bin" / "sio")
fails = 0


def expect(name, cond, res=None):
    global fails
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else f"  -> {str(res)[:300]}"))
    fails += 0 if cond else 1


def sio(cwd, *args, actor="agent:claude"):
    r = subprocess.run([SIO, *args], cwd=cwd, capture_output=True, text=True,
                       env={**ENV, "SPECITOUT_ACTOR": actor})
    try:
        return r.returncode, json.loads(r.stdout)
    except json.JSONDecodeError:
        return r.returncode, {"raw": r.stdout + r.stderr}


if not (EX / "Specification").exists():
    print(f"skipped: no examples at {EX} (set SPECITOUT_EXAMPLES)")
    sys.exit(0)
TMP = Path(tempfile.mkdtemp())
ENV = {**os.environ, "HOME": str(TMP / "home"), "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
(TMP / "home" / ".claude").mkdir(parents=True)
for d in ("Definition", "Specification", "Implementation"):
    shutil.copytree(EX / d, TMP / d, ignore=shutil.ignore_patterns(".git"))
IMP, SPEC, DEF = TMP / "Implementation", TMP / "Specification", TMP / "Definition"
(IMP / ".specitout" / "sdd.json").write_text(json.dumps({
    "project": "Example-Impl", "kind": "implementation", "forge": "none", "tiers": {"implementation": {"repository": "."}},
    "upstream": {"specification": {"repository": "../Specification", "pin": "1.40.0"}}, "specVersion": "1.40.0",
    "review": {"preset": "standard"}}))
for d in (DEF, SPEC, IMP):
    for c in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "init"]):
        subprocess.run(["git", *c], cwd=d, env=ENV, capture_output=True)

# Test stage
rc, r = sio(IMP, "issues", "create", "--type", "test", "--title", "Verification: F-12", "--body", "items",
            "--spec-ref", "R-WS-002", "--spec-version", "1.40.0")
vi = str((r.get("created") or {}).get("id"))
expect("verification issue filed", rc == 0 and vi != "None", r)
rc, r = sio(IMP, "items", "add", "--work-item", "F-12", "--issue", vi, "--kind", "verify", "--ref", "R-WS-002.C2",
            "--title", "Add leaves the project clean", "--expected", "clean")
expect("verification item added", rc == 0 and r.get("added") == f"V-{vi}.1", r)
sio(IMP, "items", "add", "--work-item", "F-12", "--issue", vi, "--kind", "accept", "--ref", "F-12.AC1", "--title", "Edits appear")
rc, r = sio(IMP, "items", "result", f"V-{vi}.1", "--outcome", "fail", "--observed", "dirty", "--bug")
bug = r.get("bug")
expect("an agent's result is an observation and files a bug", rc == 0 and not r["decision"] and bug, r)
rc, r = sio(IMP, "items", "add", "--work-item", "F-12", "--issue", vi, "--kind", "verify", "--ref", "R-WS-002.C2",
            "--title", "Regression", "--replaces", f"V-{vi}.1")
expect("a regression item needs a failed item", rc == 1 and "error" in r, r)
sio(IMP, "items", "result", f"V-{vi}.1", "--outcome", "fail", actor="human:qa")
rc, r = sio(IMP, "items", "add", "--work-item", "F-12", "--issue", vi, "--kind", "verify", "--ref", "R-WS-002.C2",
            "--title", "Regression", "--replaces", f"V-{vi}.1")
expect("regression item replaces the failed one", rc == 0, r)
rc, r = sio(IMP, "items", "accept", "--work-item", "F-12", actor="human:po")
expect("acceptance refused while items are pending", rc == 1, r)
sio(IMP, "items", "result", f"V-{vi}.3", "--outcome", "pass", actor="human:qa")
sio(IMP, "items", "result", f"V-{vi}.2", "--outcome", "pass", actor="human:po")
rc, r = sio(IMP, "items", "accept", "--work-item", "F-12")
expect("an agent cannot accept", rc == 1, r)
rc, r = sio(IMP, "items", "accept", "--work-item", "F-12", actor="human:po")
expect("the PO accepts once every item passed", rc == 0 and r.get("accepted") == "F-12", r)

# Correct stage
sio(IMP, "issues", "edit", str(bug), "--spec-ref", "R-WS-002.C2", "--spec-version", "1.40.0", actor="agent:issue-reviewer")
rc, r = sio(IMP, "correct", "file", str(bug), "--layer", "specification", "--title", "t", "--body", "b", actor="agent:issue-reviewer")
expect("no correction without an analysis comment", rc == 1, r)
sio(IMP, "issues", "comment", str(bug), "--body", "Cause: C2 is silent on ignored files. Layer: specification. Fix: say so.",
    actor="agent:issue-reviewer")
rc, r = sio(IMP, "correct", "file", str(bug), "--layer", "specification", "--title", "C2: ignored files", "--body", "why",
            actor="agent:issue-reviewer")
expect("correction filed upstream, bug at spec-gap", rc == 0 and r.get("label") == "spec-gap"
       and str(r.get("project", "")).endswith("Specification"), r)
cid = r.get("correction", "#0").split("#")[1]
rc, r = sio(IMP, "correct", "status", "--release")
expect("not released before the correction is approved", rc == 0 and not r["spec_gap"][0]["may_start"], r)
sio(SPEC, "issues", "label", cid, "--set", "approved", actor="human:architect")
rc, r = sio(IMP, "correct", "status", "--release")
expect("released once approved", rc == 0 and r["spec_gap"][0].get("released"), r)
rc, r = sio(IMP, "issues", "show", str(bug))
expect("bug back at diagnosed", r.get("lifecycle") == "diagnosed", r)

# Deliver
subprocess.run(["git", "add", "-A"], cwd=IMP, env=ENV)
subprocess.run(["git", "commit", "-qm", f"Fix the store (#{bug})"], cwd=IMP, env=ENV)
rc, r = sio(IMP, "release", "check")
names = {c["check"]: c["ok"] for c in r.get("readiness", {}).get("checks", [])}
expect("readiness report lists the checks; pins behind fail", rc == 0 and r["candidate"]["work_items"] == ["F-12"]
       and names.get("pins consistent along the chain") is False, r)
notes = TMP / "notes.md"
notes.write_text("Offline editing.")
rc, r = sio(IMP, "release", "record", "1.0.0", "--notes-file", str(notes), "--go-by", "agent:claude", "--override", "x")
expect("the go is a person's", rc == 1, r)
rc, r = sio(IMP, "release", "record", "1.0.0", "--notes-file", str(notes), "--go-by", "human:po")
expect("a failing readiness report needs an override", rc == 1, r)
rc, r = sio(IMP, "release", "record", "1.0.0", "--notes-file", str(notes), "--go-by", "human:po", "--override", "pins", "--tag")
expect("record written and tagged", rc == 0 and r.get("tag") == "v1.0.0" and Path(r["record"]).exists(), r)
rc, r = sio(IMP, "release", "record", "1.0.0", "--notes-file", str(notes), "--go-by", "human:po", "--override", "x")
expect("a record is permanent", rc == 1, r)

# Coverage, plan, config
rc, r = sio(IMP, "coverage", "--gaps", "--area", "WS")
expect("coverage gaps", rc == 0 and "R-WS-002" in r["gaps"]["outdated"] and r["requirements"] > 0, r)
rc, r = sio(IMP, "plan")
expect("plan in waves", rc == 0 and r["waves"], r)
rc, r = sio(IMP, "config", "set", "delegation.changelog", '{"harness":"qwen","model":"m"}')
expect("config set is a dry run", rc == 0 and r["dry_run"] and not (TMP / "home/.claude/specitout.json").exists(), r)
sio(IMP, "config", "set", "pricing.m", '{"input":1,"output":2,"cache_read":0.1,"cache_write":1}', "--apply")
rc, r = sio(IMP, "config", "check")
expect("config check reports the missing context block", rc == 0 and any("context block" in p for p in r["problems"]), r)
rc, r = sio(IMP, "config", "set", "delegation.nope", "null")
expect("unknown delegation function refused", rc == 1, r)

# Ingest and design-tool drafts
docx = TMP / "brief.docx"
with zipfile.ZipFile(docx, "w") as z:
    z.writestr("word/document.xml", '<w:document><w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>'
               '<w:r><w:t>Feature request</w:t></w:r></w:p><w:p><w:r><w:t>Crews lose reports.</w:t></w:r></w:p></w:body></w:document>')
png = TMP / "shot.png"
png.write_bytes(b"\x89PNG\r\n")
rc, r = sio(DEF, "source", "ingest", "--file", str(docx), "--file", str(png), "--title", "Brief", "--issue", "3")
expect("ingest batch with text and asset sources", rc == 0 and r.get("batch", "").startswith("ING-")
       and [s["text"] for s in r["sources"]] == [True, False], r)
expect("ingested text quoted", "Crews lose reports." in Path(r["sources"][0]["path"]).read_text())
subprocess.run([str(ROOT / "bin" / "sio-docs"), "draft", "R-WS-001"], cwd=SPEC, capture_output=True)
with open(SPEC / "spec/requirements/R-WS-001/.draft/requirement.md", "a") as f:
    f.write("C99: from ArchItOut\n")
rc, r = sio(SPEC, "change", "drafts")
expect("change drafts lists an outside draft", rc == 0 and r["drafts"][0]["id"] == "R-WS-001"
       and r["drafts"][0]["changed"] == ["requirement.md"] and r["next"], r)

shutil.rmtree(TMP, ignore_errors=True)
print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
