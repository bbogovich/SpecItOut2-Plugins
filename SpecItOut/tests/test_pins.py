#!/usr/bin/env python3
"""Cross-tier pins and suspects (P79 phase 2): a definition change raises design suspects, in one repository
and across repositories; a clause citation is suspect only when that clause changed; repin clears a suspect.

    python3 tests/test_pins.py

Everything happens in a temporary directory, with HOME pointed inside it.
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
TMP = Path(tempfile.mkdtemp(prefix="sio-pins-")).resolve()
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


def suspects(root, tier=None):
    r = docs(root, "suspects", "--json", *(["--tier", tier] if tier else []))
    return json.loads(r.stdout)


def init(layout, d):
    r = run([SIO, "init", "--name", "Acme", "--layout", layout, "--dir", str(TMP / d), "--design", "yes", "--apply"])
    expect(f"{layout}: init", r.returncode == 0, r.stdout + r.stderr)
    return TMP / d


def item_file(root, iid):
    return next(p for p in root.rglob(f"{iid}/*.md") if p.name not in ("prose.md", "base.md") and not p.name.startswith("CR-")
                and ".draft" not in p.parts and re.search(rf"^id: {re.escape(iid)}$", p.read_text(), re.M))


def set_body(p: Path, clauses: str, extra_meta: str = "") -> None:
    text = p.read_text()
    head, _, _ = text[4:].partition("\n---\n")
    p.write_text("---\n" + head + extra_meta + "\n---\n\n" + clauses + "\n")


def feature(root, fid):
    narr = root / "definition" / "narrative" / "features.md"
    if not narr.exists():
        narr.write_text("---\ntitle: Features\n---\n\n# Features\n\n<!-- slot: main -->\n")
    docs(root, "new", fid, "--tier", "definition", "--page", "features.md", "--title", "Add a task")
    set_body(item_file(root, fid), "AC1: a task is added\nAC2: the list shows it")


def revise(root, iid, old, new):
    docs(root, "draft", iid)
    d = next(root.rglob(f"{iid}/.draft"))
    f = next(p for p in d.glob("*.md") if p.name != "prose.md")
    f.write_text(f.read_text().replace(old, new))
    docs(root, "record", iid, "--kind", "revision", "--summary", "change")


def usecase(root, uid, serves, satisfies):
    docs(root, "new", uid, "--tier", "design", "--title", "Add a task")
    set_body(item_file(root, uid), "G1: add a task\nS1: types a title\nS2: presses Add",
             f"\nserves: [{serves}]\nsatisfies: [{satisfies}]")


def scenario(label, def_root, des_root):
    feature(def_root, "F-1")
    docs(def_root, "release", "--tier", "definition", "--bump", "minor", "--summary", "F-1")
    usecase(des_root, "UC-GEN-01", "F-1 (S1 S2)", "F-1.AC1")
    docs(des_root, "release", "--tier", "design", "--bump", "minor", "--summary", "UC")
    meta = item_file(des_root, "UC-GEN-01").read_text()
    expect(f"{label}: the new design item is pinned to the definition it was written against",
           "pins: [definition@0.2.0]" in meta, meta[:400])
    s = suspects(des_root, "design")
    expect(f"{label}: nothing suspect yet", s["suspects"] == [] and s["unpinned"] == [], s)

    revise(def_root, "F-1", "AC2: the list shows it", "AC2: the list shows it first")
    docs(def_root, "release", "--tier", "definition", "--bump", "minor", "--summary", "AC2")
    s = suspects(des_root, "design")
    got = sorted((x["key"], x["cites"]) for x in s["suspects"])
    expect(f"{label}: a definition change raises the design suspect; the unchanged clause citation stays clear",
           got == [("serves", "F-1 (S1 S2)")], s)
    expect(f"{label}: the suspect names the parts it affects", s["suspects"] and s["suspects"][0]["parts"] == ["S1", "S2"], s)

    revise(def_root, "F-1", "AC1: a task is added", "AC1: a task is added with a due date")
    docs(def_root, "release", "--tier", "definition", "--bump", "minor", "--summary", "AC1")
    got = sorted((x["key"], x["cites"]) for x in suspects(des_root, "design")["suspects"])
    expect(f"{label}: the changed clause makes its citation suspect", got == [("satisfies", "F-1.AC1"), ("serves", "F-1 (S1 S2)")], got)

    r = docs(des_root, "repin", "UC-GEN-01")
    expect(f"{label}: repin", "definition@0.4.0" in r.stdout, r.stdout)
    expect(f"{label}: no suspect after repin", suspects(des_root, "design")["suspects"] == [])

    revise(des_root, "UC-GEN-01", "S2: presses Add", "S2: presses Add or Return")
    meta = item_file(des_root, "UC-GEN-01").read_text()
    cr = next(item_file(des_root, "UC-GEN-01").parent.glob("CR-*.md")).read_text()
    expect(f"{label}: a record pins the item and its change record", "pins: [definition@0.4.0]" in meta and "pins:" in cr, meta[:300])
    loc = json.loads(docs(des_root, "locate", "the user presses Return to add", "--tier", "design").stdout)
    expect(f"{label}: locate finds the use case from loose words, with the clause", loc and loc[0]["id"] == "UC-GEN-01"
           and "S2" in loc[0]["clauses"], loc)
    r = docs(des_root, "suspects")
    expect(f"{label}: text form keeps the summary line", r.stdout.strip().endswith("# 0 suspect citation(s)"), r.stdout)


# -- consolidated: definition and design in one repository, read in place ---------------------------------------
spec = init("consolidated", "c") / "Acme-Specification"
dj = json.loads((spec / ".specitout" / "docs.json").read_text())
expect("consolidated: design reads the definition in place", dj["tiers"]["design"]["upstream"] == ["definition"], dj["tiers"]["design"])
expect("consolidated: the specification reads definition and design in place",
       dj["tiers"]["spec"].get("upstream") == ["definition", "design"], dj["tiers"]["spec"])
scenario("consolidated", spec, spec)

# a specification item citing an upstream ID that does not exist is an error once the upstream can be read
docs(spec, "new", "R-GEN-001", "--tier", "spec", "--title", "Store a task")
p = item_file(spec, "R-GEN-001")
p.write_text(p.read_text().replace("\n---\n", "\nsource: [F-9]\n---\n", 1))
r = docs(spec, "check", ok=False)
expect("an upstream citation that does not resolve fails the check", "cites F-9, which is not in the upstream" in r.stdout + r.stderr,
       (r.stdout + r.stderr)[-600:])

# -- within one tier: repin settles a citation without a record; constrains/constrained_by is one link ----------
shutil.rmtree(item_file(spec, "R-GEN-001").parent)
docs(spec, "release", "--tier", "design", "--bump", "patch", "--summary", "settle the scenario's pending design change")
for rid, meta in (("R-GEN-002", ""), ("R-GEN-003", "\nrequires: [R-GEN-002]"),
                  ("R-GEN-004", "\nconstrains: [R-GEN-005]"), ("R-GEN-005", "\nconstrained_by: [R-GEN-004]"),
                  ("R-GEN-006", "\nconstrains: [R-GEN-007]"), ("R-GEN-007", "")):
    docs(spec, "new", rid, "--tier", "spec", "--title", rid)
    set_body(item_file(spec, rid), "C1: it holds", meta)
docs(spec, "release", "--tier", "spec", "--bump", "minor", "--summary", "requirements")
revise(spec, "R-GEN-002", "C1: it holds", "C1: it holds firmly")
revise(spec, "R-GEN-005", "C1: it holds", "C1: it holds firmly")
revise(spec, "R-GEN-006", "C1: it holds", "C1: it holds firmly")
r = docs(spec, "release", "--bump", "patch", "--summary", "revisions")
expect("release without --tier takes the one tier with pending content", r.stdout.strip().startswith("spec "), r.stdout)
got = sorted((x["item"], x["key"], x["cites"]) for x in suspects(spec, "spec")["suspects"])
expect("same tier: the citer is suspect; a changed constrained item never makes its constraint suspect; a one-sided "
       "constrains is checked on the constrained item",
       got == [("R-GEN-003", "requires", "R-GEN-002"), ("R-GEN-007", "constrained_by", "R-GEN-006")], got)
r = docs(spec, "repin", "R-GEN-003")
expect("repin works within a tier", "spec@" in r.stdout and not list(item_file(spec, "R-GEN-003").parent.glob("CR-*.md")), r.stdout)
got = [x["item"] for x in suspects(spec, "spec")["suspects"]]
expect("repin within the tier clears that suspect and writes no record", got == ["R-GEN-007"], got)
r = docs(spec, "repin", "--all", "--tier", "spec")
expect("repin --all settles the rest at once", json.loads(r.stdout)["repinned"] == ["R-GEN-007"]
       and suspects(spec, "spec")["suspects"] == [], r.stdout)
revise(spec, "R-GEN-004", "C1: it holds", "C1: it holds firmly")
revise(spec, "UC-GEN-01", "S1: types a title", "S1: types a short title")
r = docs(spec, "release", "--bump", "patch", "--summary", "two tiers", ok=False)
expect("release refuses to guess between tiers with pending content", r.returncode and "--pending" in r.stderr + r.stdout, r.stderr)
r = docs(spec, "release", "--pending", "--bump", "patch", "--summary", "two tiers")
expect("release --pending releases each tier with pending content",
       sorted(ln.split()[0] for ln in r.stdout.split("\n") if ln.strip()) == ["design", "spec"], r.stdout)
got = [(x["item"], x["cites"]) for x in suspects(spec, "spec")["suspects"]]
expect("the two-sided constraint raises one suspect, on the constrained item", got == [("R-GEN-005", "R-GEN-004")], got)

# -- federated: the design reads the definition from its repository ----------------------------------------------
base = init("federated", "f")
des, dfn = base / "Acme-Design", base / "Acme-Definition"
dj = json.loads((des / ".specitout" / "docs.json").read_text())
expect("federated: the design names the definition's repository",
       dj["tiers"]["design"]["upstream"] == [{"tier": "definition", "repository": "../Acme-Definition"}], dj["tiers"]["design"])
sj = json.loads((base / "Acme-Specification" / ".specitout" / "docs.json").read_text())
expect("federated: the specification names both upstream repositories",
       [u["tier"] for u in sj["tiers"]["spec"]["upstream"]] == ["definition", "design"], sj["tiers"]["spec"])
scenario("federated", dfn, des)

if not os.environ.get("KEEP"):
    shutil.rmtree(TMP, ignore_errors=True)
print(f"\n{'FAILED' if fails else 'OK'}: {fails} failure(s)")
sys.exit(1 if fails else 0)
