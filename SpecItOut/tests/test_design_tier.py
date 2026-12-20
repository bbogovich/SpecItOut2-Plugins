#!/usr/bin/env python3
"""The design tier (P79): a tier built from an outline and page plans. A small tier in a temp dir: items rendered
through the per-kind templates (stub and written), reverse relations, links across pages and to hand-written
anchors, a generated flowchart, a mockup with callouts, an image mockup tracked by hash, the nav from the outline,
and each P79 §16 error the check must raise."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "lib" / "sio_docs.py"
tmp = Path(tempfile.mkdtemp())
proj = tmp / "proj"
fails = 0


def expect(name, ok, detail=""):
    global fails
    if not ok:
        fails += 1
        print(f"FAIL {name}: {str(detail)[:1500]}")


def sd(*args):
    r = subprocess.run([sys.executable, str(DOCS), "--root", str(proj), *args], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def write(rel, text):
    p = proj / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def item(rel, meta: dict, clauses: list, files: dict | None = None):
    fm = "\n".join(f"{k}: [{', '.join(v)}]" if isinstance(v, list) else f"{k}: {v}" for k, v in meta.items())
    write(rel, f"---\n{fm}\n---\n" + "".join(f"{l}: {t}\n" for l, t in clauses))
    for name, text in (files or {}).items():
        write(str(Path(rel).parent / name), text)


cfg = json.loads((ROOT / "templates" / "docs.design.json").read_text())
cfg["title"] = "Acme Design"
write(".specitout/docs.json", json.dumps({"docs": "docs", "site": "site.yml", "tiers": {"design": cfg}}))
write("site.yml", "site_name: Acme\n")
shutil.copytree(ROOT / "templates" / "design", proj / "design", dirs_exist_ok=True)
shutil.rmtree(proj / "design" / "templates")
write("design/areas.md", "| Code | Slug | Title | Stage | Personas |\n|---|---|---|---|---|\n"
                         "| DEF | define | Define features | Define | PER-PO |\n| ARC | architect | Architect | Architect | all |\n")
write("design/outline.md", "- Overview: index.md\n- Use cases:\n    - Define: use-cases/define.md\n"
                           "- Screens:\n    - Define view: screens/define.md\n- Personas:\n    - Product Owner: personas/po.md\n"
                           "- Requirements: requirements.md\n- Architect: use-cases/architect.md\n")
write("design/narrative/index.md", "# Acme design\n\nWelcome.\n")
write("design/narrative/use-cases/define.md",
      "---\nux_status: stub\narea: DEF\n---\n\n# {{area title}} use cases\n\n**Stage:** {{area stage}} · **Primary personas:** "
      "{{area personas}} · **Count:** {{count usecases area=DEF}}\n\n<!-- list: usecases area=DEF template=usecase.row -->\n\n"
      "<!-- each: usecases area=DEF -->\n\n## Flows\n\n<!-- each: flows -->\n")
write("design/narrative/screens/define.md", "# Define view\n\n<!-- list: screens area=DEF template=screen.row -->\n\n<!-- each: screens -->\n")
write("design/narrative/use-cases/architect.md", "---\narea: ARC\n---\n# Architect\n\n**Primary personas:** {{area personas}}\n\n<!-- each: usecases area=ARC -->\n")
write("design/narrative/personas/po.md", "---\nabout: [PER-PO]\n---\n# Product Owner (stakeholder)\n\nThe PO.\n")
write("design/narrative/requirements.md", "# UX requirements\n\n### UXR-GEN-003 Suspects shown { #uxr-gen-003 }\n\nText.\n")

item("design/usecases/UC-DEF-01/usecase.md",
     {"id": "UC-DEF-01", "title": "Capture an idea", "status": "draft", "version": "pending", "rev": 0, "area": "DEF",
      "persona": "PER-PO", "release": "MVP", "screens": ["SCR-DEF-01", "DLG-DEF-02"]},
     [("G1", "File a proposed feature from a short brief.")])
item("design/usecases/UC-DEF-05/usecase.md",
     {"id": "UC-DEF-05", "title": "File a change request", "status": "draft", "version": "pending", "rev": 0, "area": "DEF",
      "persona": "PER-PO", "actors": "definition-author agent", "release": "MVP", "screens": ["DLG-DEF-02"],
      "uxr": ["UXR-GEN-003"], "example": "true", "sources": "E2E §12."},
     [("G1", "Ask for a change."), ("P1", "The feature is approved."), ("P2", "The user is the PO."), ("T1", "**Change request…**"),
      ("S1", "The app opens DLG-DEF-02."), ("S2", "The PO chooses **Kind**."), ("X1", "S2 — unsure → the sheet explains."),
      ("X2", "S2 — revision with nothing superseded → File disabled."), ("X3", "S1 — offline → filed locally."),
      ("O1", "An issue exists."), ("K1", "Define gate."), ("W1", "`sio issues create`.")])
item("design/usecases/UC-ARC-05/usecase.md",
     {"id": "UC-ARC-05", "title": "Raise a change", "status": "draft", "version": "pending", "rev": 0, "area": "ARC",
      "persona": "all", "release": "V2", "screens": ["DLG-DEF-02"]}, [("G1", "Raise it.")])
item("design/flows/FL-DEF-05/flow.md",
     {"id": "FL-DEF-05", "title": "File a change request", "status": "draft", "version": "pending", "rev": 0, "area": "DEF",
      "realizes": ["UC-DEF-05"]},
     [("N1", 'start "PO on feature detail" [SCR-DEF-01] → N2'), ("N2", 'decision "Kind?" → N3 "Additive" | N4 "Revision" (UC-DEF-05.X2)'),
      ("N3", 'agent "Agent drafts" → N4'), ("N4", 'end "Filed"')],
     {"sequence.mmd": "sequenceDiagram\n  PO->>App: open DLG-DEF-02\n", "prose.md": "- Runs without the PO.\n"})
item("design/flows/FL-DEF-01/flow.md",
     {"id": "FL-DEF-01", "title": "Capture an idea", "status": "draft", "version": "pending", "rev": 0, "area": "DEF",
      "realizes": ["UC-DEF-01"]}, [])
item("design/screens/SCR-DEF-01/screen.md",
     {"id": "SCR-DEF-01", "title": "Feature board", "status": "draft", "version": "pending", "rev": 0, "area": "DEF",
      "kind": "view", "maturity": "stub", "order": 1}, [])
item("design/screens/DLG-DEF-02/screen.md",
     {"id": "DLG-DEF-02", "title": "New change request", "status": "draft", "version": "pending", "rev": 0, "area": "DEF",
      "kind": "sheet", "maturity": "draft", "maturity_note": "mockup drawn", "order": 2, "used_by": "every gate"},
     [("E1", "kind | issue labels | segmented control"), ("S1", "revision-empty: File disabled")],
     {"mockup.html": '<div class="sio-mock" markdown="0"><span class="mk" style="left:1px">1</span><span class="mk">2</span></div>\n',
      "callouts.md": "1 → E1: **Kind** is required.\n2 → S1: Filing creates `F-12.CR-2`.\n", "prose.md": "File a change request.\n"})
sd("build")
dp = proj / "docs"
uc = (dp / "use-cases/define.md").read_text() if (dp / "use-cases/define.md").exists() else ""
sc = (dp / "screens/define.md").read_text() if (dp / "screens/define.md").exists() else ""

# --- rendering
expect("page header from areas.md and counts", "# Define features use cases" in uc and "**Stage:** Define" in uc
       and "[Product Owner (stakeholder)](../personas/po.md)" in uc and "**Count:** 2" in uc, uc[:500])
expect("plan-only front matter dropped, other keys kept", uc.startswith("---\nux_status: stub\n---\n"), uc[:80])
expect("index row links on the same page", "| [UC-DEF-01](#uc-def-01) | Capture an idea | [Product Owner (stakeholder)](../personas/po.md) | MVP |" in uc, uc)
expect("stub use case renders stub text", "**Preconditions.** _To write._" in uc and "**Main success scenario.**\n\n1. _To write._" in uc, uc)
expect("written use case: numbered lists set off as blocks", "**Preconditions.**\n\n1. The feature is approved.\n2. The user is the PO." in uc, uc)
expect("alternatives labelled by step", "- **2a** unsure → the sheet explains.\n- **2b** revision with nothing superseded → File disabled.\n- **1a** offline" in uc, uc)
expect("worked-example admonition", '!!! example "Worked example"' in uc, uc)
expect("links to another page and to a hand-written anchor", "[DLG-DEF-02](../screens/define.md#dlg-def-02)" in uc
       and "[UXR-GEN-003](../requirements.md#uxr-gen-003)" in uc, uc)
expect("flow column from the reverse of realizes", "[FL-DEF-05](#fl-def-05)" in uc, uc)
arc = (dp / "use-cases/architect.md").read_text() if (dp / "use-cases/architect.md").exists() else ""
expect("label for a literal persona", "**Primary personas:** All personas" in arc and "| All personas | — | V2 |" in arc, arc)
expect("flow: screens through its use case", "Use case [UC-DEF-05](#uc-def-05) · screens [DLG-DEF-02](../screens/define.md#dlg-def-02)" in uc, uc)
expect("flow: generated chart", "flowchart TD" in uc and 'N1(["PO on feature detail"])' in uc and 'N2 -- "Additive" --> N3' in uc
       and 'N3["Agent drafts"]:::agent' in uc, uc)
expect("flow: sequence fenced, notes as a block", "**Sequence.**\n\n```mermaid\nsequenceDiagram" in uc and "**Notes.**\n\n- Runs without the PO." in uc, uc)
expect("stub flow", "**Flow chart.** _To draw._" in uc, uc)
expect("screen: reverse use cases in area order, after a free-text scope", "**Use cases:** every gate, [UC-DEF-01](../use-cases/define.md#uc-def-01), "
       "[UC-DEF-05](../use-cases/define.md#uc-def-05), [UC-ARC-05](../use-cases/architect.md#uc-arc-05)" in sc, sc)
expect("screen: status falls back to maturity", "**Kind:** view · **Use cases:** [UC-DEF-01](../use-cases/define.md#uc-def-01) · **Status:** stub" in sc, sc)
expect("screen: mockup and callouts", '<div class="calloutlist">\n<div><span class="num">1</span><strong>Kind</strong> is required.</div>' in sc
       and "<code>F-12.CR-2</code>" in sc and "**Mockup.**\n\n<div class=\"sio-mock\"" in sc, sc)
expect("screen: element rows follow the table header", "|---|---|---|\n| kind | issue labels | segmented control |" in sc, sc)
expect("screen: stub mockup text", '**Mockup.** _To draw._' in sc, sc)
expect("screen: order key orders the index", sc.index("[SCR-DEF-01](#scr-def-01)") < sc.index("[DLG-DEF-02](#dlg-def-02)"), sc[:400])
mk = (proj / "mkdocs.yml").read_text() if (proj / "mkdocs.yml").exists() else ""
expect("nav generated from the outline", "nav:\n  - Overview: index.md\n  - Use cases:\n      - Define: use-cases/define.md" in mk, mk)

code, out = sd("check")
expect("check passes on the tier", code == 0, out)
code, out = sd("coverage")
expect("coverage warns about an unreached screen", "SCR-DEF-01: no use case" not in out and "UC-ARC-05: no a flow" in out, out)

# --- image mockup, tracked by hash
(proj / "design/screens/SCR-DEF-01/mockup.png").write_bytes(b"\x89PNG fake")
write("design/screens/SCR-DEF-01/callouts.md", "1 @ 10,20 → SCR-DEF-01.E1: The board.\n")
item("design/screens/SCR-DEF-01/screen.md",
     {"id": "SCR-DEF-01", "title": "Feature board", "status": "draft", "version": "pending", "rev": 0, "area": "DEF",
      "kind": "view", "maturity": "stub", "order": 1}, [("E1", "board | items | drag")])
sd("build")
sc = (dp / "screens/define.md").read_text()
expect("image mockup: markers drawn, image copied", '<img src="../assets/items/SCR-DEF-01/mockup.png"' in sc
       and 'style="left:10px;top:20px"><span class="num">1</span></div>' in sc and (dp / "assets/items/SCR-DEF-01/mockup.png").exists(), sc)
sys.path.insert(0, str(ROOT / "lib"))
import sio_docs  # noqa: E402
t = sio_docs.load_tier(proj, "design")
expect("image tracked by hash", t.items["SCR-DEF-01"].state.files.get("mockup.png", "").startswith(sio_docs.BINARY_MARK), t.items["SCR-DEF-01"].state.files)
code, out = sd("check")
expect("check passes with the image mockup", code == 0, out)

# --- release, then a change record through a draft keeps the image
code, out = sd("release", "--tier", "design", "--bump", "minor", "--summary", "First design")
code, out = sd("draft", "SCR-DEF-01")
expect("draft copies the binary", (proj / "design/screens/SCR-DEF-01/.draft/mockup.png").exists(), out)
dr = proj / "design/screens/SCR-DEF-01/.draft/screen.md"
dr.write_text(dr.read_text().replace("title: Feature board", "title: Feature board (all items)"))
(proj / "design/screens/SCR-DEF-01/.draft/mockup.png").write_bytes(b"\x89PNG new")
code, out = sd("record", "SCR-DEF-01", "--kind", "revision", "--summary", "New screenshot")
expect("record keeps the new image", code == 0 and (proj / "design/screens/SCR-DEF-01/mockup.png").read_bytes() == b"\x89PNG new", out)
sd("build")
code, out = sd("check")
expect("check passes after the change record", code == 0, out)

# --- P79 §16 errors
def broken(name, mutate, needle):
    snap = tmp / "snap"
    shutil.rmtree(snap, ignore_errors=True)
    shutil.copytree(proj, snap)
    mutate()
    sd("build")
    code, out = sd("check")
    expect(name, code == 1 and needle in out, out)
    shutil.rmtree(proj)
    shutil.copytree(snap, proj)


def edit(rel, a, b):
    p = proj / rel
    p.write_text(p.read_text().replace(a, b))


broken("unresolved reference", lambda: edit("design/usecases/UC-DEF-01/usecase.md", "SCR-DEF-01", "SCR-DEF-09"), "screens cites SCR-DEF-09")
broken("downstream reference", lambda: edit("design/usecases/UC-DEF-01/usecase.md", "persona: PER-PO", "persona: PER-PO\nuxr: [R-ISSUE-031]"), "downstream")
broken("clause letter not allowed", lambda: edit("design/screens/DLG-DEF-02/screen.md", "S1: revision", "X1: revision"), "has no X clauses")
broken("alternative cites a missing step", lambda: edit("design/usecases/UC-DEF-05/usecase.md", "X3: S1", "X3: S9"), "cites step S9")
broken("marker without callout", lambda: edit("design/screens/DLG-DEF-02/callouts.md", "2 → S1: Filing creates `F-12.CR-2`.\n", ""), "marker(s) 2 without a callout")
broken("callout cites a missing clause", lambda: edit("design/screens/DLG-DEF-02/callouts.md", "1 → E1", "1 → E7"), "cites E7")
broken("flow node leads nowhere", lambda: edit("design/flows/FL-DEF-05/flow.md", 'agent "Agent drafts" → N4', 'agent "Agent drafts" → N9'), "N9, which is not a node")
broken("item rendered twice", lambda: write("design/narrative/screens/define.md", "# Define view\n\n<!-- each: screens -->\n\n<!-- include: SCR-DEF-01 -->\n"), "rendered in full on 2 pages")
broken("item rendered nowhere", lambda: write("design/narrative/screens/define.md", "# Define view\n\n<!-- include: SCR-DEF-01 -->\n"), "DLG-DEF-02: rendered in full on no page")
broken("page plan missing from the outline", lambda: write("design/narrative/extra.md", "# Extra\n"), "extra.md is not in the outline")
broken("chart.mmd disagrees with the N clauses",
       lambda: write("design/flows/FL-DEF-05/chart.mmd", "flowchart TD\n  a([PO on feature detail]) --> k{Kind?}\n  k -- Additive --> g[Agent drafts]:::agent --> e([Filed])\n"),
       "N edge 'Kind?' → 'Filed' (Revision) is not in chart.mmd")
# --- R-DOCS-030: a mockup or an exemption per screen
def scr(n, files=None, extra=None, clauses=None):
    meta = {"id": f"SCR-DEF-{n}", "title": f"Screen {n}", "status": "draft", "version": "pending", "rev": 0, "area": "DEF",
            "kind": "view", "maturity": "stub", "order": 20 + int(n)}
    meta.update(extra or {})
    item(f"design/screens/SCR-DEF-{n}/screen.md", meta, clauses or [], files)


def set_cfg(**kw):
    dj = json.loads((proj / ".specitout/docs.json").read_text())
    for k, v in kw.items():
        if v is None:
            dj["tiers"]["design"].pop(k, None)
        else:
            dj["tiers"]["design"][k] = v
    write(".specitout/docs.json", json.dumps(dj))


def variant(mutate):
    """Run `mutate` on a copy of the tier, then build, check and coverage; the tier is restored."""
    snap = tmp / "snap9"
    shutil.rmtree(snap, ignore_errors=True)
    shutil.copytree(proj, snap)
    mutate()
    sd("build")
    c, o = sd("check")
    cc, co = sd("coverage", "--tier", "design")
    shutil.rmtree(proj)
    shutil.copytree(snap, proj)
    return c, o, co


PACK = {"pack": "swiftui"}
# TC-1: missing mockup: error with a pack, warning without
c, o, co = variant(lambda: (scr("09"), set_cfg(mockups=PACK)))
expect("pack named: a screen without mockup or exemption fails check", c == 1 and "SCR-DEF-09: no mockup and no exemption — draw it in the swiftui pack (a .mockitdown file in its folder) or write mockup: none — <reason>" in o, o)
c, o, co = variant(lambda: scr("09"))
expect("no pack named: check passes", c == 0, o)
expect("no pack named: coverage warns for the screen, naming base",
       "SCR-DEF-09: no mockup and no exemption — draw it in the base pack" in co, co)
expect("no pack named: one tier warning", co.count('design tier names no mockup pack ("mockups": {"pack": …} in .specitout/docs.json): screens without a mockup are warnings until it does (vio-docs mockups pack <id>)') == 1, co)
c, o, co = variant(lambda: (scr("09"), set_cfg(mockups={"pack": "Swift UI"})))
expect("pack with a space or capitals is an error", c == 1 and "mockups" in o and "pack" in o, o)
c, o, co = variant(lambda: (scr("09"), set_cfg(mockups="swiftui")))
expect("mockups that is not an object is an error", c == 1 and "mockups" in o and "object" in o, o)
c, o, co = variant(lambda: set_cfg(mockups=PACK))
expect("pack named: the drawn screens pass", c == 0, o)

# TC-2: what counts as a mockup, and the exemption
for name, files in (("screen.mockitdown", {"screen.mockitdown": "@Screen(pack: \"swiftui\") {}\n"}), ("mockup.html", {"mockup.html": '<div class="sio-mock" markdown="0"></div>\n'})):
    c, o, co = variant(lambda: (scr("09", files), set_cfg(mockups=PACK)))
    expect(f"{name} counts as a mockup", c == 0, o)
c, o, co = variant(lambda: (scr("09"), (proj / "design/screens/SCR-DEF-09/mockup.png").write_bytes(b"\x89PNG"), set_cfg(mockups=PACK)))
expect("a top-level image counts as a mockup", c == 0, o)
c, o, co = variant(lambda: (scr("09", {"prose.md": "```mockitdown\n@Screen {}\n```\n"}), set_cfg(mockups=PACK)))
expect("a mockitdown fence in prose.md does not count", c == 1 and "SCR-DEF-09: no mockup and no exemption" in o, o)
for form in ("none — a system dialog", "none - a system dialog"):
    c, o, co = variant(lambda: (scr("09", extra={"mockup": form}), set_cfg(mockups=PACK)))
    expect(f"exemption {form!r} passes", c == 0, o)
for bad in ("none", "todo", "none —", "none — "):
    c, o, co = variant(lambda: (scr("09", extra={"mockup": bad}), set_cfg(mockups=PACK)))
    expect(f"mockup: {bad!r} is an error", c == 1 and 'SCR-DEF-09: mockup: must be "none — <reason>"' in o, o)
c, o, co = variant(lambda: (write("design/usecases/UC-DEF-01/usecase.md", (proj / "design/usecases/UC-DEF-01/usecase.md").read_text().replace("persona: PER-PO", "persona: PER-PO\nmockup: none — x")), set_cfg(mockups=PACK)))
expect("mockup: on a use case is an error", c == 1 and 'UC-DEF-01: mockup: must be "none — <reason>"' in o, o)
c, o, co = variant(lambda: (scr("09", {"screen.mockitdown": "@Screen {}\n"}, {"mockup": "none — x"}), set_cfg(mockups=PACK)))
expect("both a mockup and an exemption passes, with the stale warning", c == 0 and "SCR-DEF-09: has a mockup; its exemption is stale" in co, (o, co))
c, o, co = variant(lambda: (scr("09", extra={"status": "retired"}), set_cfg(mockups=PACK)))
expect("a retired screen needs neither", c == 0, o)

# TC-3: tags, pack and counts in coverage
c, o, co = variant(lambda: (scr("09", {"screen.mockitdown": '@Screen { Button.id("E1") }\n'}, clauses=[("E1", "a | b | button"), ("E2", "c | d | field")]),
                            set_cfg(mockups=PACK)))
expect("untagged E clause warned, tagged one not", "SCR-DEF-09: E2 is not tagged in the mockup (.id(\"E2\"))" in co and "SCR-DEF-09: E1 is not" not in co, (o, co))
c, o, co = variant(lambda: (scr("09", {"screen.mockitdown": '@Screen(pack: "fluent") {}\n'}), set_cfg(mockups=PACK)))
expect("a mockup in another pack is warned", "SCR-DEF-09: the mockup draws in fluent, the tier's pack is swiftui" in co, co)
c, o, co = variant(lambda: (scr("09", extra={"mockup": "none — x"}), scr("10"), scr("11", extra={"status": "retired"})))
expect("counts line, retired screens left out", "mockups: 2 drawn, 1 exempt, 1 missing of 4 screens" in co, co)
# a HackCAD-like tier (131 screens, no mockup, no pack named) must keep building: warnings only
c, o, co = variant(lambda: [scr(f"{n:03d}") for n in range(100, 231)])
expect("131 screens without mockups and without a pack: check passes", c == 0, o[-600:])
expect("131 screens without mockups and without a pack: coverage warns for each, once for the tier",
       co.count("no mockup and no exemption — draw it in the base pack") == 131 and co.count("design tier names no mockup pack") == 1
       and "missing of 133 screens" in co and "0 error(s)" in co, co[-600:])
print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
