#!/usr/bin/env python3
"""A new item recorded while pending (`sio change start --new`, then `record`) is released replayable: the first
release drops the records made before it, so the item is new at that version (issue #3). `sio-docs collapse`
repairs an item released that way before the fix; it refuses anything else.

    python3 tests/test_first_release.py

Everything happens in a temporary directory, with HOME pointed inside it.
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIO, SIO_DOCS = str(ROOT / "bin" / "sio"), str(ROOT / "bin" / "sio-docs")
TMP = Path(tempfile.mkdtemp(prefix="sio-first-release-")).resolve()
ENV = {**os.environ, "HOME": str(TMP / "home"), "SPECITOUT_ACTOR": "agent:test", "GIT_AUTHOR_NAME": "t",
       "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
(TMP / "home").mkdir()
fails = 0


def expect(name, cond, res=None):
    global fails
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else f"  -> {str(res)[:700]}"))
    fails += 0 if cond else 1


def run(cmd, cwd=TMP):
    return subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True, text=True)


def docs(root, *a, ok=True):
    r = run([SIO_DOCS, "--root", str(root), *a])
    if ok and r.returncode:
        raise SystemExit(f"sio-docs {' '.join(a)} failed:\n{r.stdout}{r.stderr}")
    return r


def item_file(root, iid):
    return next(p for p in root.rglob(f"{iid}/*.md") if p.name not in ("prose.md", "base.md") and not p.name.startswith("CR-")
                and ".draft" not in p.parts and re.search(rf"^id: {re.escape(iid)}$", p.read_text(), re.M))


def new_and_record(root, rid):
    """Create an item and record its first content while it is still pending, as `sio change start --new` does."""
    docs(root, "new", rid, "--tier", "spec", "--title", rid)
    docs(root, "draft", rid)
    d = item_file(root, rid).parent / ".draft"
    f = next(p for p in d.glob("*.md") if p.name != "prose.md")
    text = f.read_text()
    f.write_text(text[:text.index("\n---\n") + 5] + "\nC1: it holds\nV1: it fails otherwise\n")
    docs(root, "record", rid, "--kind", "revision", "--summary", "first content")
    return item_file(root, rid).parent


def check(root):
    r = docs(root, "check", "--tier", "spec", ok=False)
    return r.returncode, r.stdout + r.stderr


def released_the_old_way(folder: Path, version: str) -> None:
    """Rewrite an item as release_tier did before the fix: status active and the version stamped, records kept."""
    prim = item_file(spec, folder.name)
    prim.write_text(prim.read_text().replace("status: draft", "status: active").replace("version: pending", f"version: {version}"))
    for cr in folder.glob("CR-*.md"):
        cr.write_text(cr.read_text().replace("version: pending", f"version: {version}"))


r = run([SIO, "init", "--name", "Acme", "--layout", "consolidated", "--dir", str(TMP / "c"), "--apply"])
expect("init", r.returncode == 0, r.stdout + r.stderr)
spec = TMP / "c" / "Acme-Specification"
docs(spec, "build")

# -- the fix: the first release drops records made while the item was pending ------------------------------------
it = new_and_record(spec, "R-GEN-001")
expect("a record on a pending item writes base.md and CR-1", (it / "base.md").exists() and (it / "CR-1.md").exists())
docs(spec, "release", "--tier", "spec", "--bump", "minor", "--summary", "first")
meta = item_file(spec, "R-GEN-001").read_text()
expect("the first release drops base.md and the records", not (it / "base.md").exists() and not list(it.glob("CR-*.md")))
expect("the released item is active, rev 0, at the release's version",
       "status: active" in meta and "rev: 0" in meta and re.search(r"^version: \d+\.\d+\.\d+$", meta, re.M), meta[:400])
expect("the released content is kept", "C1: it holds" in meta, meta)
docs(spec, "build")
code, out = check(spec)
expect("check passes after the first release", code == 0, out[-800:])

# a later change records history as usual
docs(spec, "draft", "R-GEN-001")
f = next(p for p in (it / ".draft").glob("*.md") if p.name != "prose.md")
f.write_text(f.read_text().replace("C1: it holds", "C1: it holds firmly"))
docs(spec, "record", "R-GEN-001", "--kind", "revision", "--summary", "firmer")
docs(spec, "release", "--tier", "spec", "--bump", "patch", "--summary", "second")
expect("a change after the first release keeps base.md and CR-1", (it / "base.md").exists() and (it / "CR-1.md").exists())
docs(spec, "build")
code, out = check(spec)
expect("check passes after the second release", code == 0, out[-800:])
r = docs(spec, "collapse", "R-GEN-001", ok=False)
expect("collapse refuses a released item's real history", r.returncode and "nothing to collapse" in r.stderr, r.stdout + r.stderr)

# -- the repair: an item released before the fix ------------------------------------------------------------------
# R-GEN-004 is recorded while pending, then stamped by hand as the old release did (base.md and CR-1 kept, only
# status and version changed), with the version of an existing change set.
v3 = docs(spec, "release", "--tier", "spec", "--bump", "patch", "--summary", "third").stdout.strip().split()[-1]
b = new_and_record(spec, "R-GEN-004")
released_the_old_way(b, v3)
docs(spec, "build")
code, out = check(spec)
expect("an item released the old way fails check with drift and a repair hint",
       code and "R-GEN-004: base.md + CRs do not reproduce the current files (drift)" in out
       and "sio-docs collapse R-GEN-004" in out, out[-800:])

# collapse refuses when the files were also edited outside a record
prim = item_file(spec, "R-GEN-004")
saved = prim.read_text()
prim.write_text(saved.replace("C1: it holds", "C1: it holds, edited by hand"))
r = docs(spec, "collapse", "R-GEN-004", ok=False)
expect("collapse refuses an item edited without a record", r.returncode and "edited without a change record" in r.stderr,
       r.stdout + r.stderr)
prim.write_text(saved)

r = docs(spec, "collapse", "R-GEN-004")
expect("collapse repairs it", "removed base.md and 1 change record(s)" in r.stdout, r.stdout)
meta = item_file(spec, "R-GEN-004").read_text()
expect("the repaired item is active, rev 0, content kept", "status: active" in meta and "rev: 0" in meta
       and "C1: it holds" in meta and not (b / "base.md").exists(), meta[:400])
docs(spec, "build")
code, out = check(spec)
expect("check passes after collapse", code == 0, out[-800:])

print(f"\n{'all passed' if not fails else f'{fails} failed'} ({TMP})")
raise SystemExit(1 if fails else 0)
