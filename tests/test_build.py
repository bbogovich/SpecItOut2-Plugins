#!/usr/bin/env python3
"""build.py helpers on scratch folders: a plugin plus shared/ assemble into a staging folder (shared README
not shipped, registry merged with `extend`), a file in both homes is refused, an own topic named like a shared
one is refused, strip() removes tests, build scripts and caches, and same_tree() compares bytes and exec bits.
Run by build.py before anything is staged."""
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build  # noqa: E402

tmp = Path(tempfile.mkdtemp())
fails = 0


def expect(name, ok, detail=""):
    global fails
    if not ok:
        fails += 1
        print(f"FAIL {name}: {detail}")


sh, src = tmp / "shared", tmp / "Plug"
for d in (sh / "policies", sh / "bin", src / "policies", src / "tests", src / "scripts", src / "__pycache__"):
    d.mkdir(parents=True)
(sh / "README.md").write_text("not shipped\n")
(sh / "bin" / "tool").write_text("#!/bin/sh\n")
(sh / "bin" / "tool").chmod(0o755)
(sh / "policies" / "common.md").write_text("# common\n")
(sh / "policies" / "registry.json").write_text(json.dumps({"version": 1, "topics": {
    "common": {"file": "common.md", "summary": "s", "paths": ["a/"]}}}))
(src / "policies" / "own.md").write_text("# own\n")
(src / "policies" / "registry.json").write_text(json.dumps({"_comment": "c", "version": 1,
    "extend": {"common": {"paths": ["b/"]}}, "topics": {"own": {"file": "own.md", "summary": "o"}}}))
(src / "tests" / "test_x.py").write_text("")
(src / "scripts" / "build_plug.py").write_text("")
(src / "scripts" / "keep.py").write_text("")
(src / "__pycache__" / "x.pyc").write_text("")

out = tmp / "stage"
build.assemble("plug", src, True, out, shared=sh)
expect("own and shared files are staged", (out / "bin" / "tool").exists() and (out / "policies" / "own.md").exists()
       and (out / "policies" / "common.md").exists())
expect("shared README is not shipped", not (out / "README.md").exists())
expect("caches are not staged", not (out / "__pycache__").exists())
expect("exec bit kept", os.access(out / "bin" / "tool", os.X_OK))
reg = json.loads((out / "policies" / "registry.json").read_text())
expect("registry merged with origins and extend",
       reg["topics"]["common"]["origin"] == "shared" and reg["topics"]["own"]["origin"] == "plug"
       and reg["topics"]["common"]["paths"] == ["a/", "b/"], reg)
expect("source registry untouched", "origin" not in json.loads((src / "policies" / "registry.json").read_text())["topics"]["own"])

build.strip(out)
expect("strip removes tests and build scripts, keeps other scripts",
       not (out / "tests").exists() and not (out / "scripts" / "build_plug.py").exists() and (out / "scripts" / "keep.py").exists())

copy = tmp / "copy"
build.assemble("plug", src, True, copy, shared=sh)
build.strip(copy)
expect("same_tree: identical builds match", build.same_tree(out, copy))
(copy / "bin" / "tool").chmod(0o644)
expect("same_tree: an exec-bit change differs", not build.same_tree(out, copy))

(src / "bin").mkdir()
(src / "bin" / "tool").write_text("own copy\n")
try:
    build.assemble("plug", src, True, tmp / "stage2", shared=sh)
    expect("a file in both homes is refused", False)
except ValueError as e:
    expect("a file in both homes is refused", "bin/tool" in str(e), str(e))
(src / "bin" / "tool").unlink()

r = json.loads((src / "policies" / "registry.json").read_text())
r["topics"]["common"] = {"file": "x.md", "summary": "clash"}
(src / "policies" / "registry.json").write_text(json.dumps(r))
try:
    build.assemble("plug", src, True, tmp / "stage3", shared=sh)
    expect("an own topic named like a shared one is refused", False)
except ValueError as e:
    expect("an own topic named like a shared one is refused", "common" in str(e), str(e))

build.assemble("solo", src, False, tmp / "stage4", shared=sh)
expect("a plugin without shared/ gets none of it", not (tmp / "stage4" / "bin" / "tool").exists())

print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
