#!/usr/bin/env python3
"""Generated component diagrams: labels are safe for Mermaid (no backticks or double quotes, cut at a word), and
`<!-- diagram: components page -->` draws only the elements placed on that page and the elements they use.

    python3 tests/test_diagram.py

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
TMP = Path(tempfile.mkdtemp(prefix="sio-diagram-")).resolve()
ENV = {**os.environ, "HOME": str(TMP / "home"), "SPECITOUT_ACTOR": "agent:test", "GIT_AUTHOR_NAME": "t",
       "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
(TMP / "home").mkdir()
fails = 0


def expect(name, cond, res=None):
    global fails
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else f"  -> {str(res)[:700]}"))
    fails += 0 if cond else 1


def docs(root, *a):
    r = subprocess.run([SIO_DOCS, "--root", str(root), *a], cwd=TMP, env=ENV, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"sio-docs {' '.join(a)} failed:\n{r.stdout}{r.stderr}")
    return r


r = subprocess.run([SIO, "init", "--name", "Acme", "--layout", "consolidated", "--dir", str(TMP / "c"), "--apply"],
                   cwd=TMP, env=ENV, capture_output=True, text=True)
expect("init", r.returncode == 0, r.stdout + r.stderr)
spec = TMP / "c" / "Acme-Specification"
narr = spec / "spec" / "narrative"
for name, pid, marker in (("core.md", "ARCH.CORE", "<!-- diagram: components page -->"),
                          ("web.md", "ARCH.WEB", "<!-- diagram: components -->")):
    (narr / name).write_text(f"---\ntitle: {name}\nspec_version: 0.1.0\nstatus: draft\nupdated: 2026-11-29\npage_id: {pid}\n---\n\n"
                             f"# {name}\n\n{marker}\n\n<!-- slot: elements -->\n")


def element(eid, page, title, uses=""):
    docs(spec, "new", eid, "--tier", "spec", "--collection", "architecture", "--page", page, "--slot", "elements",
         "--title", title)
    f = spec / "spec" / "architecture" / eid / "element.md"
    head = f.read_text().split("\n---\n")[0]
    f.write_text(head + "\nlevel: module\n---\n\nP1: provides: something\n" + uses)


element("A-CORE-1", "ARCH.CORE", 'The "core" engine',
        "U1: uses A-CORE-2 — every `issues forge` and `issues migrate` command, with a long tail of words after it\n")
element("A-CORE-2", "ARCH.CORE", "Store", "U1: uses A-WEB-1 — serves pages\n")
element("A-WEB-1", "ARCH.WEB", "Web server")
element("A-WEB-2", "ARCH.WEB", "Web client", "U1: uses A-WEB-1 — requests\n")
docs(spec, "build")
docs_dir = next(p for p in spec.rglob("docs") if (p / "spec").is_dir() or any(p.rglob("core.md")))
core = next(docs_dir.rglob("core.md")).read_text()
web = next(docs_dir.rglob("web.md")).read_text()
fence = re.search(r"```mermaid\n(.*?)```", core, re.S).group(1)

expect("no backtick reaches a Mermaid label", "`" not in fence, fence)
expect("a title's double quotes become single quotes", "The 'core' engine" in fence, fence)
expect("a long label is cut at a word boundary with an ellipsis",
       re.search(r'\|"every issues forge and issues migrate…"\|', fence) is not None, fence)
expect("a page-scoped diagram shows the page's elements and what they use",
       all(f"{n}[" in fence for n in ("A_CORE_1", "A_CORE_2", "A_WEB_1")), fence)
expect("… and nothing else", "A_WEB_2" not in fence, fence)
expect("… with the edges of the page's own elements only", "A_WEB_2 -->" not in fence, fence)
expect("the unscoped marker still draws the whole tier", all(f"{n}[" in web for n in ("A_CORE_1", "A_WEB_2")), web[:600])

print(f"\n{'all passed' if not fails else f'{fails} failed'} ({TMP})")
raise SystemExit(1 if fails else 0)
