#!/usr/bin/env python3
"""`sio-docs mockups` (R-DOCS-031, F-DOCS-12): the list, `exempt` (named screens and --missing, as one recorded change
that is released by the caller), and `pack`. A small design tier, then a 131-screen one: released screens, never
released ones, open drafts, drawn and already exempt screens, and the refusals that must write nothing."""
from __future__ import annotations

import json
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


def sd(*args, env=None):
    import os
    e = {**os.environ, **(env or {})}
    r = subprocess.run([sys.executable, str(DOCS), "--root", str(proj), *args], capture_output=True, text=True, env=e)
    return r.returncode, r.stdout + r.stderr


def write(rel, text):
    p = proj / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def scr(n, files=None, extra=None, kind="SCR"):
    meta = {"id": f"{kind}-DEF-{n}", "title": f"Screen {n}", "status": "draft", "version": "pending", "rev": 0, "area": "DEF",
            "kind": "view", "maturity": "stub", "order": int(n)}
    meta.update(extra or {})
    fm = "\n".join(f"{k}: {v}" for k, v in meta.items())
    write(f"design/screens/{kind}-DEF-{n}/screen.md", f"---\n{fm}\n---\nE1: element | source | behaviour\n")
    for name, text in (files or {}).items():
        write(f"design/screens/{kind}-DEF-{n}/{name}", text)


def snap():
    return {str(p.relative_to(proj)): p.read_bytes() for p in sorted(proj.rglob("*")) if p.is_file() and ".git" not in p.parts}


def refused(name, args, needle):
    before = snap()
    c, o = sd("mockups", *args)
    expect(f"{name}: refused", c != 0 and needle in o, (c, o))
    expect(f"{name}: nothing written", snap() == before)


def mk():
    shutil.rmtree(proj, ignore_errors=True)
    cfg = json.loads((ROOT / "templates" / "docs.design.json").read_text())
    cfg["title"] = "Acme Design"
    cfg["upstream"] = []
    write(".specitout/docs.json", json.dumps({"docs": "docs", "site": "site.yml", "tiers": {"design": cfg, "definition": {"title": "D", "docs_prefix": "definition", "source": "definition", "collections": {"features": {"dir": "features", "file": "feature.md", "prefix": ["F"]}}}}}, indent=2, ensure_ascii=False) + "\n")
    write("site.yml", "site_name: Acme\n")
    shutil.copytree(ROOT / "templates" / "design", proj / "design", dirs_exist_ok=True)
    shutil.rmtree(proj / "design" / "templates")
    write("design/areas.md", "| Code | Slug | Title | Stage | Personas |\n|---|---|---|---|---|\n| DEF | define | Define | Define | all |\n")
    write("design/outline.md", "- Overview: index.md\n- Screens:\n    - Define: screens/define.md\n")
    write("design/narrative/index.md", "# Acme\n\nWelcome.\n")
    write("design/narrative/screens/define.md", "# Define\n\n<!-- each: screens -->\n")
    (proj / "definition").mkdir()


def set_pack(p):
    dj = json.loads((proj / ".specitout/docs.json").read_text())
    dj["tiers"]["design"]["mockups"] = {"pack": p}
    write(".specitout/docs.json", json.dumps(dj, indent=2, ensure_ascii=False) + "\n")


# --- the list (C1)
mk()
scr("01", {"screen.mockitdown": '@Screen {}\n'})
scr("02", extra={"mockup": "none — a system dialog"})
scr("03")
scr("04", extra={"status": "retired"})
scr("05", kind="DLG")
c, o = sd("mockups")
j = json.loads(o) if c == 0 else {}
expect("list: tier, no pack, counts, retired left out",
       j.get("tier") == "design" and j.get("pack") is None and j.get("counts") == {"drawn": 1, "exempt": 1, "missing": 2}
       and [s["id"] for s in j["screens"]] == ["DLG-DEF-05", "SCR-DEF-01", "SCR-DEF-02", "SCR-DEF-03"], o)
by = {s["id"]: s for s in j.get("screens", [])}
expect("list: file for drawn, reason for exempt", by["SCR-DEF-01"] == {"id": "SCR-DEF-01", "state": "drawn", "file": "screen.mockitdown"}
       and by["SCR-DEF-02"] == {"id": "SCR-DEF-02", "state": "exempt", "reason": "a system dialog"}
       and by["SCR-DEF-03"] == {"id": "SCR-DEF-03", "state": "missing"}, o)
c, o = sd("mockups", "--tier", "design")
expect("list: --tier", c == 0 and json.loads(o)["tier"] == "design", o)
refused("list: a tier without screens", ["--tier", "definition"], "no screens collection")

# --- refusals (C3)
ok = ["exempt", "SCR-DEF-03", "--reason", "not drawn", "--issue", "6"]
refused("empty reason", ["exempt", "SCR-DEF-03", "--reason", "  ", "--issue", "6"], "--reason is empty")
refused("reason of several lines", ["exempt", "SCR-DEF-03", "--reason", "a\nb", "--issue", "6"], "one line")
refused("no --issue", ["exempt", "SCR-DEF-03", "--reason", "x"], "--issue")
refused("ids and --missing", [*ok, "--missing"], "not both")
refused("neither ids nor --missing", ["exempt", "--reason", "x", "--issue", "6"], "--missing")
refused("an ID that is not a screen", ["exempt", "F-1", "--reason", "x", "--issue", "6"], "F-1: not a screen")
refused("a screen with a mockup", ["exempt", "SCR-DEF-01", "--reason", "x", "--issue", "6"], "SCR-DEF-01: has a mockup")
refused("an exempt screen is never overwritten", ["exempt", "SCR-DEF-02", "--reason", "x", "--issue", "6"], "SCR-DEF-02: is already exempt")
refused("one bad ID among good ones writes nothing", ["exempt", "SCR-DEF-03", "SCR-DEF-01", "--reason", "x", "--issue", "6"], "SCR-DEF-01")
refused("a retired screen", ["exempt", "SCR-DEF-04", "--reason", "x", "--issue", "6"], "SCR-DEF-04: is retired")
scr("06", extra={"mockup": "todo"})
refused("--missing meets an invalid mockup: value", ["exempt", "--missing", "--reason", "x", "--issue", "6"], "SCR-DEF-06: has an invalid mockup")

# --- pack refuses while screens are missing (C5), invalid ids (C5)
refused("pack while screens are missing", ["pack", "base"], "SCR-DEF-03")
refused("pack: names the command", ["pack", "base"], 'mockups exempt --missing --reason "<text>" --issue <n>')
refused("pack: a bad id", ["pack", "Swift UI"], "not a pack id")

# --- 131 screens in the states a real tier has
mk()
for n in range(100, 200):                                # 100 released screens
    scr(str(n))
scr("100", {"screen.mockitdown": "@Screen {}\n"})        # drawn
scr("101", extra={"mockup": "none — already exempt"})   # exempt
c, o = sd("release", "--tier", "design", "--bump", "minor", "--summary", "First design")
expect("setup: first release", c == 0, o)
for n in range(200, 231):                                # 31 never released
    scr(str(n))
c, o = sd("draft", "SCR-DEF-110")                        # an open draft on a released screen
expect("setup: draft", c == 0, o)
write("design/screens/SCR-DEF-110/.draft/screen.md", (proj / "design/screens/SCR-DEF-110/.draft/screen.md").read_text().replace("E1:", "E1:").rstrip("\n") + "\nE2: extra | x | y\n")
n_missing = json.loads(sd("mockups")[1])["counts"]
expect("setup: 131 screens, 1 drawn, 1 exempt", sum(n_missing.values()) == 131 and n_missing["drawn"] == 1 and n_missing["exempt"] == 1, n_missing)
set_cfg_before = (proj / ".specitout/docs.json").read_bytes()
drawn_before = (proj / "design/screens/SCR-DEF-100/screen.md").read_bytes() + (proj / "design/screens/SCR-DEF-100/screen.mockitdown").read_bytes()
exempt_before = (proj / "design/screens/SCR-DEF-101/screen.md").read_bytes()
n_sets = len(list((proj / "design/changes").glob("*.md")))

c, o = sd("mockups", "pack", "swiftui")
expect("AC3 before: pack refused while 129 are missing", c != 0 and "129 screen(s)" in o, o)
c, o = sd("mockups", "exempt", "--missing", "--reason", "legacy screen, drawn later", "--issue", "6")
expect("exempt --missing succeeds", c == 0, o)
r = json.loads(o) if c == 0 else {}
expect("129 exempted: one in place per never-released, the rest recorded", r.get("exempted") == 129 and len(r["in_place"]) == 31 and len(r["recorded"]) == 98, o[:300])
expect("exempt wrote no release", len(list((proj / "design/changes").glob("*.md"))) == n_sets and (proj / "design/VERSION").read_text().strip() == "0.1.0", sd("mockups")[1][:200])
expect("drawn and exempt screens untouched",
       (proj / "design/screens/SCR-DEF-100/screen.md").read_bytes() + (proj / "design/screens/SCR-DEF-100/screen.mockitdown").read_bytes() == drawn_before
       and (proj / "design/screens/SCR-DEF-101/screen.md").read_bytes() == exempt_before)
st = json.loads(sd("mockups")[1])
expect("every screen now drawn or exempt", st["counts"] == {"drawn": 1, "exempt": 130, "missing": 0} and
       all(s["state"] == "exempt" and s["reason"] == "legacy screen, drawn later" for s in st["screens"] if s["id"] not in ("SCR-DEF-100", "SCR-DEF-101")), st["counts"])
cr = (proj / "design/screens/SCR-DEF-120/CR-1.md").read_text()
expect("released screen: an editorial record with the summary", "kind: editorial" in cr and "mockup exemption: legacy screen, drawn later (#6)" in cr and "issue: 6" in cr, cr)
d = (proj / "design/screens/SCR-DEF-110")
expect("open draft: edited, recorded and removed", not (d / ".draft").exists() and "E2: extra" in (d / "screen.md").read_text()
       and "mockup: none — legacy screen, drawn later" in (d / "screen.md").read_text() and (d / "CR-1.md").exists())
expect("never released: edited in place, no record", not (proj / "design/screens/SCR-DEF-210/CR-1.md").exists()
       and "mockup: none — legacy screen, drawn later" in (proj / "design/screens/SCR-DEF-210/screen.md").read_text())
after = snap()
c, o = sd("mockups", "exempt", "--missing", "--reason", "another reason", "--issue", "7")
expect("re-run changes nothing", c == 0 and json.loads(o)["exempted"] == 0 and snap() == after, o)
c, o = sd("release", "--tier", "design", "--bump", "patch", "--summary", "Exemptions")
expect("one release for all of them", c == 0 and len(list((proj / "design/changes").glob("*.md"))) == n_sets + 1, o)
vers = set()
for p in (proj / "design/screens").glob("*/screen.md"):
    for line in p.read_text().split("\n"):
        if line.startswith("version:"):
            vers.add(line)
expect("every screen is at a released version", "version: pending" not in vers, vers)
sd("build")
c, o = sd("check", "--tier", "design")
expect("check passes after the exemptions are released", c == 0, o[-800:])
c, o = sd("mockups", "pack", "swiftui")
expect("pack succeeds", c == 0 and json.loads(o) == {"tier": "design", "pack": "swiftui", "pack_checked": False}, o)
dj = json.loads(set_cfg_before)
dj["tiers"]["design"]["mockups"] = {"pack": "swiftui"}
expect("pack keeps every other key, two-space indentation", (proj / ".specitout/docs.json").read_text() == json.dumps(dj, indent=2, ensure_ascii=False) + "\n")
sd("build")
c, o = sd("check", "--tier", "design")
expect("check passes with the pack named", c == 0, o[-800:])
scr("300")
c, o = sd("check", "--tier", "design")
expect("a new screen without either now fails check", c != 0 and "SCR-DEF-300: no mockup and no exemption" in o, o[-400:])

shutil.rmtree(proj / "design/screens/SCR-DEF-300")
# --- C6: the pack is checked when mockitdown can be imported
fake = tmp / "fake" / "mockitdown"
fake.mkdir(parents=True)
(fake / "__init__.py").write_text("")
(fake / "packs.py").write_text("class _R:\n    def ids(self):\n        return ['base', 'fluent']\n\n\ndef registry(extra=()):\n    return _R()\n")
env = {"PYTHONPATH": str(tmp / "fake")}
before = snap()
c, o = sd("mockups", "pack", "swiftui", env=env)
expect("C6: an unknown pack is refused, the known ones listed", c != 0 and "base, fluent" in o and snap() == before, o)
c, o = sd("mockups", "pack", "fluent", env=env)
expect("C6: a known pack is written and checked", c == 0 and json.loads(o)["pack_checked"] is True
       and json.loads((proj / ".specitout/docs.json").read_text())["tiers"]["design"]["mockups"] == {"pack": "fluent"}, o)
print("all passed" if not fails else f"{fails} failed")
shutil.rmtree(tmp, ignore_errors=True)
sys.exit(1 if fails else 0)
