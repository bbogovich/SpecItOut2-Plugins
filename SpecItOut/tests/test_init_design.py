#!/usr/bin/env python3
"""sio init with the design tier (P79) in each layout, and the definition's handoff into it.

    python3 tests/test_init_design.py

Everything happens in a temporary directory, with HOME pointed inside it.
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
TMP = Path(tempfile.mkdtemp(prefix="sio-init-design-")).resolve()
ENV = {**os.environ, "HOME": str(TMP / "home"), "SPECITOUT_ACTOR": "agent:test", "GIT_AUTHOR_NAME": "t",
       "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
(TMP / "home").mkdir()
fails = 0


def expect(name, cond, res=None):
    global fails
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else f"  -> {str(res)[:600]}"))
    fails += 0 if cond else 1


def run(cmd, cwd=TMP):
    return subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True, text=True)


def sio(*args, cwd=TMP):
    r = run([SIO, *args], cwd)
    try:
        return r.returncode, json.loads(r.stdout)
    except json.JSONDecodeError:
        return r.returncode, {"raw": r.stdout + r.stderr}


def init(layout, d, *extra):
    rc, out = sio("init", "--name", "Acme", "--layout", layout, "--dir", str(TMP / d), *extra, "--apply")
    expect(f"{layout}: init applied", rc == 0 and out.get("applied"), out)
    return TMP / d


def check(repo, label):
    r = run([SIO_DOCS, "--root", str(repo), "check"])
    expect(f"{label}: sio-docs check", r.returncode == 0, r.stdout[-600:] + r.stderr[-300:])


def manifest(repo):
    return json.loads((repo / ".specitout" / "sdd.json").read_text())


def docs_json(repo):
    return json.loads((repo / ".specitout" / "docs.json").read_text())


# -- consolidated: definition, design and specification in one repository ---------------------------
base = init("consolidated", "c", "--design", "yes")
spec = base / "Acme-Specification"
m = manifest(spec)
expect("consolidated: kind lists the three document tiers", m["kind"] == ["definition", "design", "specification"], m["kind"])
expect("consolidated: design tier in the manifest", m["tiers"]["design"]["source"] == "design/", m["tiers"])
dj = docs_json(spec)
expect("consolidated: docs.json tiers", list(dj["tiers"]) == ["definition", "design", "spec"], list(dj["tiers"]))
expect("consolidated: design reads the definition in place", dj["tiers"]["design"]["upstream"] == ["definition"], dj["tiers"]["design"])
expect("consolidated: definition keeps no UX-n collection", "design" not in dj["tiers"]["definition"]["collections"])
expect("consolidated: specification may cite design IDs", "SCR-" in dj["tiers"]["spec"]["external_prefixes"])
expect("consolidated: render templates stay in the plugin", not (spec / "design" / "templates").exists())
mk = (spec / "mkdocs.yml").read_text()
expect("consolidated: design section from the outline", "  - Design:\n      - Overview: design/index.md" in mk, mk[-600:])
check(spec, "consolidated")

# a definition release handed off into the design tier and the specification beside it
narr = spec / "definition" / "narrative" / "features.md"
narr.write_text("---\ntitle: Features\n---\n\n# Features\n\n<!-- slot: main -->\n")
site = spec / "site.yml"
site.write_text(site.read_text().replace("      - Home: definition/index.md\n",
                                         "      - Home: definition/index.md\n      - Features: definition/features.md\n"))
for fid, title in (("F-1", "Add a task"), ("F-2", "Nightly export")):
    r = run([SIO_DOCS, "--root", str(spec), "new", fid, "--page", "features.md", "--title", title])
    expect(f"new {fid}", r.returncode == 0, r.stdout + r.stderr)
f2 = next(spec.glob("definition/**/F-2/requirement.md"))
f2.write_text(f2.read_text().replace("\n---\n", "\ndesign: none — runs unattended\n---\n", 1))
r = run([SIO_DOCS, "--root", str(spec), "release", "--tier", "definition", "--bump", "minor", "--summary", "Two features"])
expect("definition released", r.returncode == 0, r.stdout + r.stderr)
run([SIO_DOCS, "--root", str(spec), "build"])
run(["git", "add", "-A"], spec)
run(["git", "commit", "-qm", "definition 0.2.0"], spec)
rc, plan = sio("handoff", "--to", ".", "--tier", "definition", "--from", "0.1.0", cwd=spec)
expect("handoff dry run targets design and specification", rc == 0 and plan.get("targets") == ["design", "specification"], plan)
kinds = sorted((i["spec-ref"], i["type"]) for i in plan.get("issues") or [])
expect("a design issue only for the feature with a UI",
       kinds == [("F-1", "design"), ("F-1", "requirement"), ("F-2", "requirement")], kinds)
rc, made = sio("handoff", "--to", ".", "--tier", "definition", "--from", "0.1.0", "--file", cwd=spec)
expect("handoff filed", rc == 0 and len(made.get("created") or []) == 3, made)
rc, lst = sio("issues", "list", "--project", str(spec), "--state", "all", cwd=spec)
issues = {i["id"]: i for i in lst.get("issues") or []}
design_n = next((n for n, i in issues.items() if i.get("type") == "design"), None)
req = next((i for i in issues.values() if i.get("type") == "requirement" and "F-1" in (i.get("title") or "")), {})
rc, shown = sio("issues", "show", str(req.get("id")), "--project", str(spec), cwd=spec)
deps = (shown.get("issue") or shown).get("depends_on") or []
expect("the requirement issue depends on the design issue", design_n is not None and any(str(d).endswith(f"#{design_n}") for d in deps), shown)

# -- federated: the design in its own repository -------------------------------------------------------
base = init("federated", "f", "--design", "yes")
des = base / "Acme-Design"
expect("federated: a design repository", manifest(des)["kind"] == "design", manifest(des))
dj = docs_json(des)
expect("federated: one tier, its own site", list(dj["tiers"]) == ["design"] and dj["site"] == "design/site.yml", dj)
expect("federated: the definition is read from its repository (P79 phase 2)",
       dj["tiers"]["design"]["upstream"] == [{"tier": "definition", "repository": "../Acme-Definition"}], dj["tiers"]["design"])
mk = (des / "mkdocs.yml").read_text()
expect("federated: nav from the outline", "nav:\n  - Overview: index.md" in mk, mk[-400:])
check(des, "federated")
rc, out = sio("issues", "create", "--project", str(des), "--type", "design", "--title", "Design F-1", "--body", "x", cwd=des)
expect("federated: the issue client accepts a design issue", rc == 0, out)

# -- standalone: every tier with the code ---------------------------------------------------------------
base = init("standalone", "s", "--impl-kind", "cli", "--lang", "python", "--design", "yes", "--no-scaffold")
app = base / "Acme"
m = manifest(app)
expect("standalone: one repository holds every tier",
       m["kind"] == ["definition", "design", "specification", "implementation"], m["kind"])
for d in ("definition", "design", "spec"):
    expect(f"standalone: {d}/ beside the code", (app / d / "VERSION").exists())
check(app, "standalone")
rc, out = sio("issues", "create", "--project", str(app), "--type", "feature", "--title", "x", "--body", "y", cwd=app)
expect("standalone: feature is an implementation issue (needs spec refs)", rc != 0 and "spec" in json.dumps(out), out)
rc, out = sio("issues", "create", "--project", str(app), "--type", "change-request", "--title", "x", "--body", "y", cwd=app)
expect("standalone: change-request is the definition's", rc == 0, out)

# -- no UI: no design tier -----------------------------------------------------------------------------------
base = init("consolidated", "n", "--impl-kind", "library", "--lang", "python", "--no-scaffold")
expect("library: no design tier", not (base / "Acme-Specification" / "design").exists()
       and "design" not in manifest(base / "Acme-Specification")["kind"])

# -- the design tier names its mockup pack (R-LIFE-029 C1, C2) ----------------------------------------------
for layout, d, who in (("consolidated", "mp1", "Acme-Specification"), ("federated", "mp2", "Acme-Design"),
                       ("standalone", "mp3", "Acme")):
    extra = ["--impl-kind", "cli", "--lang", "python", "--no-scaffold"] if layout == "standalone" else []
    repo = init(layout, d, "--design", "yes", *extra)
    repo = repo / who
    expect(f"{layout}: the design tier names the base pack", docs_json(repo)["tiers"]["design"].get("mockups") == {"pack": "base"},
           docs_json(repo)["tiers"]["design"])
    expect(f"{layout}: sdd.json names no pack", "mockups" not in json.dumps(manifest(repo)))
    check(repo, f"{layout} with a pack")
repo = init("consolidated", "mp4", "--design", "yes", "--mockup-pack", "fluent") / "Acme-Specification"
expect("--mockup-pack fluent is written", docs_json(repo)["tiers"]["design"]["mockups"] == {"pack": "fluent"}, docs_json(repo))
repo = init("consolidated", "mp5", "--design", "no") / "Acme-Specification"
expect("no design tier: no mockups key anywhere", "mockups" not in json.dumps(docs_json(repo)))
for d, extra in (("mp6", ["--design", "no", "--mockup-pack", "fluent"]), ("mp7", ["--design", "yes", "--mockup-pack", "Bad Pack"]),
                 ("mp8", ["--impl-kind", "library", "--mockup-pack", "fluent"])):
    rc, out = sio("init", "--name", "Acme", "--layout", "consolidated", "--dir", str(TMP / d), *extra, "--apply")
    expect(f"refused {extra}", rc != 0 and not (TMP / d).exists(), out)

if not os.environ.get("KEEP"):
    shutil.rmtree(TMP, ignore_errors=True)
print(f"\n{'FAILED' if fails else 'OK'}: {fails} failure(s)")
sys.exit(1 if fails else 0)
