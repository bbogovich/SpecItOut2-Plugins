#!/usr/bin/env python3
"""sio init beyond the named layouts: a custom grouping of tiers into repositories, products joining a shared
design repository (qualified citations `Name:F-n`), and a brief ingested into the new definition.

    python3 tests/test_init_layouts.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIO, SIO_DOCS = str(ROOT / "bin" / "sio"), str(ROOT / "bin" / "sio-docs")
TMP = Path(tempfile.mkdtemp(prefix="sio-layouts-")).resolve()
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


def sio(*args, cwd=TMP):
    r = run([SIO, *args], cwd)
    try:
        return r.returncode, json.loads(r.stdout)
    except json.JSONDecodeError:
        return r.returncode, {"raw": r.stdout + r.stderr}


def docs(root, *a):
    return run([SIO_DOCS, "--root", str(root), *a])


# -- custom: definition and design together, the specification with the code -----------------------------------
rc, out = sio("init", "--name", "Kit", "--layout", "custom", "--group", "definition,design",
              "--group", "specification,implementation", "--dir", str(TMP / "c"), "--design", "yes", "--apply")
expect("custom: init", rc == 0 and out.get("applied"), out)
dd, app = TMP / "c" / "Kit-Definition", TMP / "c" / "Kit"
expect("custom: two repositories", sorted(p.name for p in (TMP / "c").iterdir()) == ["Kit", "Kit-Definition"])
m = json.loads((dd / ".specitout" / "sdd.json").read_text())
expect("custom: the first holds definition and design", m["kind"] == ["definition", "design"], m["kind"])
sj = json.loads((app / ".specitout" / "docs.json").read_text())
expect("custom: the specification reads both from the other repository",
       sj["tiers"]["spec"]["upstream"] == [{"tier": "definition", "repository": "../Kit-Definition"},
                                           {"tier": "design", "repository": "../Kit-Definition"}], sj["tiers"]["spec"])
for r in (dd, app):
    c = docs(r, "check")
    expect(f"custom: check {r.name}", c.returncode == 0, c.stdout[-400:] + c.stderr[-300:])
rc, out = sio("init", "--name", "Kit", "--layout", "custom", "--group", "definition", "--dir", str(TMP / "x"))
expect("custom: every tier needs a group", rc != 0 and "no group holds" in json.dumps(out), out)

# -- a shared design: two products' definitions feed one design repository -------------------------------------
rc, out = sio("init", "--name", "Suite", "--layout", "federated", "--design", "yes", "--dir", str(TMP / "s"), "--apply")
expect("suite: init", rc == 0, out)
shared = TMP / "s" / "Suite-Design"
for prod in ("Calendar", "Shots"):
    rc, out = sio("init", "--name", prod, "--layout", "federated", "--design-repo", str(shared), "--dir", str(TMP / "s"), "--apply")
    expect(f"{prod}: joins the shared design", rc == 0 and (out.get("shared_design") or {}).get("upstream", {}).get("name") == prod, out)
    expect(f"{prod}: no design repository of its own", not (TMP / "s" / f"{prod}-Design").exists())
dj = json.loads((shared / ".specitout" / "docs.json").read_text())
names = [u.get("name") for u in dj["tiers"]["design"]["upstream"] if isinstance(u, dict)]
expect("the shared design reads both definitions", names[-2:] == ["Calendar", "Shots"], dj["tiers"]["design"]["upstream"])
pj = json.loads((TMP / "s" / "Calendar-Specification" / ".specitout" / "docs.json").read_text())
expect("a product's specification reads the shared design",
       {"tier": "design", "repository": "../Suite-Design"} in pj["tiers"]["spec"]["upstream"], pj["tiers"]["spec"])

for prod in ("Calendar", "Shots"):                       # each product has an F-1
    d = TMP / "s" / f"{prod}-Definition"
    (d / "definition" / "narrative" / "features.md").write_text("---\ntitle: Features\n---\n\n# Features\n\n<!-- slot: main -->\n")
    r = docs(d, "new", "F-1", "--page", "features.md", "--title", f"{prod} feature")
    expect(f"{prod}: F-1", r.returncode == 0, r.stdout + r.stderr)
    docs(d, "release", "--bump", "minor", "--summary", "F-1")
r = docs(shared, "new", "SCR-GEN-01", "--tier", "design", "--title", "Shared picker")
expect("shared screen", r.returncode == 0, r.stdout + r.stderr)
scr = next(shared.rglob("SCR-GEN-01/screen.md"))
scr.write_text(scr.read_text().replace("\n---\n", "\nserves: [Calendar:F-1 (E1), Shots:F-1 (E2), Shots:F-9]\n---\n", 1))
r = docs(shared, "check")
out = r.stdout + r.stderr
expect("a qualified citation of a missing feature does not resolve", "Shots:F-9, which does not resolve" in out, out[-800:])
expect("qualified citations of existing features resolve", "Calendar:F-1 (E1), which" not in out and "Shots:F-1 (E2), which" not in out, out[-800:])
r = docs(shared, "coverage", "--tier", "design")
expect("coverage names each product's features qualified", "Calendar:F-1" not in r.stdout and "Shots:F-1:" not in r.stdout,
       r.stdout[-600:])

# -- a brief ingested at init -----------------------------------------------------------------------------------
brief = TMP / "brief.docx"
with zipfile.ZipFile(brief, "w") as z:
    z.writestr("word/document.xml", '<w:document><w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Kiosk</w:t></w:r></w:p>'
               '<w:p><w:r><w:t>Visitors sign in at a tablet.</w:t></w:r></w:p></w:body></w:document>')
    z.writestr("word/media/image1.png", b"\x89PNG\r\n")
shot = TMP / "screen.png"
shot.write_bytes(b"\x89PNG\r\n")
rc, out = sio("init", "--name", "Kiosk", "--layout", "standalone", "--impl-kind", "app", "--lang", "python", "--no-scaffold",
              "--dir", str(TMP / "k"), "--brief", str(brief), "--brief", str(shot), "--apply")
b = out.get("brief") or {}
expect("brief: an ingest batch in the new definition", rc == 0 and b.get("batch") == "ING-1" and len(b.get("sources") or []) == 2, out)
src = TMP / "k" / "Kiosk" / "definition" / "sources"
text = (src / "SRC-1.md").read_text()
expect("brief: the document's text and its embedded image", "## Kiosk" in text and "image1.png" in text
       and (src / "assets" / "SRC-1" / "image1.png").exists(), text)
expect("brief: a screenshot is kept as an image asset", (src / "assets" / "SRC-2.png").exists()
       and "an image" in (src / "SRC-2.md").read_text())

if not os.environ.get("KEEP"):
    shutil.rmtree(TMP, ignore_errors=True)
print(f"\n{'FAILED' if fails else 'OK'}: {fails} failure(s)")
sys.exit(1 if fails else 0)
