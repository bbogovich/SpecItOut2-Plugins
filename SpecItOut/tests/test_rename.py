#!/usr/bin/env python3
"""Area-coded feature IDs: `sio-docs rename F-1 F-GEN-1` records an editorial change, keeps F-1 as an alias that
other tiers still resolve without a suspect, rewrites the tier's front-matter citations, lists text mentions,
and area codes must be listed in areas.md.

    python3 tests/test_rename.py
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIO, SIO_DOCS = str(ROOT / "bin" / "sio"), str(ROOT / "bin" / "sio-docs")
TMP = Path(tempfile.mkdtemp(prefix="sio-rename-")).resolve()
ENV = {**os.environ, "HOME": str(TMP / "home"), "SPECITOUT_ACTOR": "agent:test", "GIT_AUTHOR_NAME": "t",
       "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
(TMP / "home").mkdir()
fails = 0


def expect(name, cond, res=None):
    global fails
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else f"  -> {str(res)[:700]}"))
    fails += 0 if cond else 1


def docs(root, *a, ok=True):
    r = subprocess.run([SIO_DOCS, "--root", str(root), *a], cwd=TMP, env=ENV, capture_output=True, text=True)
    if ok and r.returncode:
        raise SystemExit(f"sio-docs {' '.join(a)} failed:\n{r.stdout}{r.stderr}")
    return r


def item_file(root, iid):
    return next(p for p in root.rglob(f"{iid}/*.md") if p.name not in ("prose.md", "base.md") and not p.name.startswith("CR-")
                and ".draft" not in p.parts and re.search(rf"^id: {re.escape(iid)}$", p.read_text(), re.M))


def set_body(p: Path, clauses: str, extra_meta: str = "") -> None:
    head, _, _ = p.read_text()[4:].partition("\n---\n")
    p.write_text("---\n" + head + extra_meta + "\n---\n\n" + clauses + "\n")


r = subprocess.run([SIO, "init", "--name", "Acme", "--layout", "consolidated", "--dir", str(TMP / "c"), "--design", "yes",
                    "--apply"], cwd=TMP, env=ENV, capture_output=True, text=True)
expect("init", r.returncode == 0, r.stdout + r.stderr)
spec = TMP / "c" / "Acme-Specification"
expect("init writes definition/areas.md", (spec / "definition" / "areas.md").exists())
narr = spec / "definition" / "narrative" / "features.md"
narr.write_text("---\ntitle: Features\n---\n\n# Features\n\nF-1 is where tasks start.\n\n<!-- slot: main -->\n")

r = docs(spec, "new", "F-ZZZ-1", "--tier", "definition", "--page", "features.md", "--title", "x", ok=False)
expect("an area code not in areas.md is refused", r.returncode and "areas.md" in r.stdout + r.stderr, r.stdout + r.stderr)

docs(spec, "new", "F-1", "--tier", "definition", "--page", "features.md", "--title", "Add a task")
set_body(item_file(spec, "F-1"), "G1: tasks are captured\nAC1: a task is added\nAC2: F-1 shows it")
docs(spec, "new", "F-2", "--tier", "definition", "--page", "features.md", "--title", "Sort tasks")
set_body(item_file(spec, "F-2"), "G1: tasks are ordered\nAC1: the list sorts", "\nrequires: [F-1]")
docs(spec, "release", "--tier", "definition", "--bump", "minor", "--summary", "F-1, F-2")
docs(spec, "new", "UC-GEN-01", "--tier", "design", "--title", "Add a task")
set_body(item_file(spec, "UC-GEN-01"), "G1: add a task\nS1: types a title", "\nserves: [F-1]\nsatisfies: [F-1.AC1]")
docs(spec, "release", "--tier", "design", "--bump", "minor", "--summary", "UC")

r = docs(spec, "rename", "F-2", "F-NOPE-2", ok=False)
expect("rename to an unlisted area is refused", r.returncode and "areas.md" in r.stdout + r.stderr, r.stdout + r.stderr)
out = json.loads(docs(spec, "rename", "F-1", "F-GEN-1").stdout)
expect("rename records the item and the citing feature", out["records"] == ["F-GEN-1", "F-2"], out)
expect("text mentions are listed, not rewritten", out["text_mentions"].get("F-GEN-1") == ["AC2"]
       and out["text_mentions"].get("narrative") == ["narrative/features.md"], out)
meta = item_file(spec, "F-GEN-1").read_text()
expect("the item keeps F-1 as an alias", "aliases: [F-1]" in meta and "AC2: F-1 shows it" in meta, meta[:500])
expect("the citing feature now requires F-GEN-1", "requires: [F-GEN-1]" in item_file(spec, "F-2").read_text())
expect("the narrative is untouched", "F-1 is where tasks start." in narr.read_text())
cr = (item_file(spec, "F-GEN-1").parent / "CR-1.md").read_text()
expect("the rename is an editorial record naming the old ID", "kind: editorial" in cr and "renamed: F-1" in cr, cr[:400])
docs(spec, "release", "--tier", "definition", "--bump", "patch", "--summary", "area codes")
docs(spec, "build")
r = docs(spec, "check", ok=False)
expect("check: the design's F-1 citations resolve through the alias",
       "[definition] UC" not in r.stdout and not re.search(r"F-1\b.*(resolve|not in)", r.stdout), r.stdout[-800:])
s = json.loads(docs(spec, "suspects", "--json", "--tier", "design").stdout)
expect("a rename raises no suspect", s["suspects"] == [], s)

item_file(spec, "F-2").write_text(item_file(spec, "F-2").read_text())   # unchanged; now cite the alias in the tier
docs(spec, "draft", "F-2")
d = next((spec / "definition").rglob("F-2/.draft"))
f = next(p for p in d.glob("*.md") if p.name != "prose.md")
f.write_text(f.read_text().replace("requires: [F-GEN-1]", "requires: [F-1]"))
docs(spec, "record", "F-2", "--kind", "editorial", "--summary", "old id")
r = docs(spec, "check", "--tier", "definition", ok=False)
expect("the tier itself may not cite a renamed item's old ID", "renamed F-GEN-1" in r.stdout, r.stdout[-600:])

if not os.environ.get("KEEP"):
    shutil.rmtree(TMP, ignore_errors=True)
print(f"\n{'FAILED' if fails else 'OK'}: {fails} failure(s)")
sys.exit(1 if fails else 0)
