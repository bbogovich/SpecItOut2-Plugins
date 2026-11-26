#!/usr/bin/env python3
"""sio proto status | evidence | coverage against a frozen prototype (adoption policy).

    python3 tests/test_proto.py

The prototype is made with plain git in the shape VibeItOut leaves it at freeze (code on main, documents on
docs, issues on issues, each tagged), so this test needs nothing from VibeItOut. Everything happens in a
temporary directory, with HOME pointed inside it.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIO, SIO_DOCS = str(ROOT / "bin" / "sio"), str(ROOT / "bin" / "sio-docs")
TMP = Path(tempfile.mkdtemp(prefix="sio-proto-")).resolve()
ENV = {**os.environ, "HOME": str(TMP / "home"), "SPECITOUT_ACTOR": "agent:test", "GIT_AUTHOR_NAME": "t",
       "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t", "GIT_CONFIG_NOSYSTEM": "1"}
(TMP / "home").mkdir()
fails = 0


def expect(name, cond, res=None):
    global fails
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else f"  -> {str(res)[:700]}"))
    fails += 0 if cond else 1


def run(cmd, cwd=TMP):
    return subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True, text=True)


def git(repo, *a):
    r = run(["git", *a], repo)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def sio(*args, cwd):
    r = run([SIO, *args], cwd)
    try:
        return r.returncode, json.loads(r.stdout)
    except json.JSONDecodeError:
        return r.returncode, {"raw": r.stdout + r.stderr}


def write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def orphan(repo: Path, branch: str, files: dict[str, str], msg: str) -> None:
    git(repo, "checkout", "-q", "--orphan", branch)
    git(repo, "rm", "-rqf", ".")
    for rel, text in files.items():
        write(repo / rel, text)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", msg)


# -- a frozen prototype ----------------------------------------------------------------------------------
P = TMP / "Todo"
P.mkdir()
git(P, "init", "-q", "-b", "main")
write(P / "app.py", "print('todo')\n")
git(P, "add", "-A"); git(P, "commit", "-qm", "first")
write(P / "app.py", "print('todo!')\n")
git(P, "add", "-A"); git(P, "commit", "-qm", "tidy\n\nIssue: #3\nRefactor: yes")
git(P, "tag", "-a", "proto-v0.2.0", "-m", "frozen")

cr = lambda n, kind, summary: f"---\nid: CR-{n}\nkind: {kind}\nversion: 0.{n}.0\nsummary: {summary}\n---\n"
orphan(P, "docs", {
    "definition/VERSION": "0.2.0\n",
    "definition/features/F-1/requirement.md": "---\nid: F-1\ntitle: Add a task\n---\n\nAC1: a task is added\n",
    "definition/features/F-1/CR-1.md": cr(1, "revision", "first"),
    "definition/features/F-1/CR-2.md": cr(2, "correction", "as built: the title is trimmed"),
    "definition/features/F-1/CR-3.md": cr(3, "revision", "as built: empty titles refused"),
    "definition/features/F-2/requirement.md": "---\nid: F-2\ntitle: Export\nreverse_engineered: true\n---\n",
    "definition/features/F-3/requirement.md": "---\nid: F-3\ntitle: Old\nstatus: retired\n---\n",
    "definition/narrative/index.md": "---\nid: F-9\n---\n",          # a page, never an item
    "specification/VERSION": "1.0.0\n",
    "specification/requirements/R-TASK-001/requirement.md": "---\nid: R-TASK-001\ntitle: Store a task\n---\n",
    "specification/requirements/R-TASK-001/TC-1.md": "---\nid: TC-1\ntitle: Stores it\n---\n",
}, "documents")
git(P, "tag", "-a", "proto-v0.2.0-docs", "-m", "frozen docs")
orphan(P, "issues", {
    "issues/issue-00001.md": "---\nid: 1\ntitle: Crash on save\ntype: bug\nstate: closed\nlabels:\n  - verified\n"
                             "spec-refs:\n  - R-TASK-001.C2\n---\n\nIt crashed.\n",
    "issues/issue-00002.md": "---\nid: 2\ntitle: Sync\ntype: feature\nstate: open\nlabels:\n  - deferred\n---\n",
    "issues/issue-00002-01.md": "---\nissue: 2\nid: 1\n---\nA comment, not an issue.\n",
}, "issues")
git(P, "tag", "-a", "proto-v0.2.0-issues", "-m", "frozen issues")
git(P, "checkout", "-q", "main")

# -- the graduated SpecItOut project (what VibeItOut's graduate --to leaves) ----------------------------------
rc, out = sio("init", "--name", "Acme", "--layout", "consolidated", "--design", "no", "--dir", str(TMP / "prod"), "--apply", cwd=TMP)
expect("init applied", rc == 0, out)
spec = TMP / "prod" / "Acme-Specification"

rc, out = sio("proto", "status", cwd=spec)
expect("a project that never graduated is refused", rc == 1 and "not graduated" in out.get("error", ""), out)

mp = spec / ".specitout" / "sdd.json"
m = json.loads(mp.read_text())
m["references"] = [{"name": "Proto", "repository": os.path.relpath(P, spec), "tag": "proto-v0.2.0",
                    "docs_tag": "proto-v0.2.0-docs", "version": "1.0.0", "definition_version": "0.2.0"}]
m["graduated_from"] = {"prototype": "Todo", "tag": "proto-v0.2.0", "issues_tag": "proto-v0.2.0-issues",
                       "known_gaps": ["no offline mode"], "health": {"status": "amber", "advice": "1 churn hot spot"}}
mp.write_text(json.dumps(m, indent=2) + "\n")
for k, t in (("SRC-1", "Prototype Todo: definition"), ("SRC-2", "Prototype Todo: specification")):
    run([SIO, "source", "add", "--title", t, "--text", "evidence"], spec)

rc, st = sio("proto", "status", cwd=spec)
expect("status reads the reference", rc == 0 and st["tags"]["issues"] == "proto-v0.2.0-issues"
       and st["versions"] == {"definition": "0.2.0", "specification": "1.0.0"}, st)
expect("status lists the sources and known gaps", set(st.get("sources") or {}) == {"SRC-1", "SRC-2"}
       and st["known_gaps"] == ["no offline mode"], st)
expect("status warns about the preset", any("fast-track" in p for p in st.get("problems", [])), st)

rc, ev = sio("proto", "evidence", cwd=spec)
expect("evidence ran", rc == 0, ev)
ids = {t: sorted(i["id"] for i in v) for t, v in (ev.get("items") or {}).items()}
expect("items per tier (a page is not an item; test cases are)",
       ids == {"definition": ["F-1", "F-2", "F-3"], "specification": ["R-TASK-001", "TC-1"]}, ids)
f1 = next((i for i in ev.get("instability") or [] if i["id"] == "F-1"), {})
expect("F-1 is unstable: three change records, two as built, one correction",
       (f1.get("changes"), f1.get("as_built"), f1.get("corrections"), f1.get("cite")) == (3, 2, 1, "Proto:F-1@0.2.0"), f1)
expect("reverse-engineered items", ev.get("reverse_engineered") == ["F-2"], ev.get("reverse_engineered"))
expect("bugs per requirement (clause cited, item counted; comments skipped)",
       ev.get("defects") == {"bugs": 1, "by_ref": {"R-TASK-001": [1]}}, ev.get("defects"))
expect("refactor commits at the tag", ev["debt"]["refactor_commits"] == 1 and ev["debt"]["health"]["status"] == "amber", ev.get("debt"))
expect("deferred issues", [i["id"] for i in ev["growth"]["deferred_issues"]] == [2], ev.get("growth"))
expect("test cases are cited at the specification's frozen version", ev.get("test_cases") == ["Proto:TC-1@1.0.0"], ev.get("test_cases"))

# the prototype's worktree changes after freeze: the evidence still comes from the tags
git(P, "checkout", "-q", "docs")
write(P / "definition" / "features" / "F-1" / "CR-4.md", cr(4, "revision", "after freeze"))
git(P, "checkout", "-q", "main")
rc, ev2 = sio("proto", "evidence", "--tier", "definition", cwd=spec)
expect("read at the tags, not the worktree", next(i for i in ev2["items"]["definition"] if i["id"] == "F-1")["changes"] == 3, ev2)

# -- coverage --------------------------------------------------------------------------------------------------
narr = spec / "definition" / "narrative" / "features.md"
write(narr, "---\ntitle: Features\n---\n\n# Features\n\n<!-- slot: main -->\n")
for fid, title in (("F-1", "Add a task"), ("F-2", "Offline mode"), ("F-3", "Bulk export")):
    r = run([SIO_DOCS, "--root", str(spec), "new", fid, "--page", "features.md", "--title", title])
    expect(f"new {fid}", r.returncode == 0, r.stdout + r.stderr)


def set_source(fid, value):
    f = next(spec.glob(f"definition/**/{fid}/requirement.md"))
    text = f.read_text()
    head, _, rest = text[4:].partition("\n---\n")
    head = "\n".join(ln for ln in head.split("\n") if not ln.startswith("source:")) + f"\nsource: {value}"
    f.write_text("---\n" + head + "\n---\n" + rest)


set_source("F-1", "[Proto:F-1@0.2.0, SRC-1]")
set_source("F-2", "[Proto:F-7@0.2.0, Proto:F-2@0.1.0]")
set_source("F-3", "[new]")
rc, cov = sio("proto", "coverage", cwd=spec)
expect("coverage ran", rc == 0, cov)
d = (cov.get("tiers") or {}).get("definition") or {}
expect("carried and not carried (a retired item is not counted)", d.get("items") == 2 and d.get("not_carried") == [], d)
expect("an unresolved citation", any("Proto:F-7" in u for u in cov.get("unresolved") or []), cov)
expect("a citation pinned to another version", any("Proto:F-2@0.1.0" in u and "0.2.0" in u for u in cov.get("repinned") or []), cov)
expect("items marked new", cov.get("new") == ["F-3"], cov.get("new"))
expect("not ok while citations are wrong", cov.get("ok") is False, cov)
set_source("F-2", "[new]")
rc, cov = sio("proto", "coverage", "--tier", "definition", cwd=spec)
d = cov["tiers"]["definition"]
expect("F-2 now not carried; ok", cov.get("ok") is True and d["not_carried"] == ["F-2"], cov)

rc, out = sio("proto", "sideways", cwd=spec)
expect("usage error exits 2", rc == 2 and "error" in out, out)

if not os.environ.get("KEEP"):
    shutil.rmtree(TMP, ignore_errors=True)
print(f"\n{'FAILED' if fails else 'OK'}: {fails} failure(s)")
sys.exit(1 if fails else 0)
