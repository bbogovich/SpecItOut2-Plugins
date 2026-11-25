#!/usr/bin/env python3
"""sync_shared.py on a scratch repository: copies shared/ into a plugin (README excluded), merges the policy
registry (own topics kept, `extend` applied), refuses a copy edited in the plugin, removes copies whose file
left shared/, and --check reports a copy behind shared/."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
tmp = Path(tempfile.mkdtemp())
shutil.copy2(REPO / "sync_shared.py", tmp / "sync_shared.py")
sh, pl = tmp / "shared", tmp / "Plug"
(sh / "policies").mkdir(parents=True)
(sh / "bin").mkdir()
(pl / "policies").mkdir(parents=True)
(sh / "README.md").write_text("not copied\n")
(sh / "bin" / "tool").write_text("v1\n")
(sh / "gone.txt").write_text("x\n")
(sh / "policies" / "common.md").write_text("# common\n")
(sh / "policies" / "registry.json").write_text(json.dumps({"version": 1, "topics": {
    "common": {"file": "common.md", "summary": "s", "paths": ["a/"]}}}))
(pl / "policies" / "registry.json").write_text(json.dumps({"_comment": "c", "version": 1,
    "extend": {"common": {"paths": ["b/"]}}, "topics": {"own": {"file": "own.md", "summary": "o", "origin": "plug"}}}))
fails = 0


def expect(name, ok, detail=""):
    global fails
    if not ok:
        fails += 1
        print(f"FAIL {name}: {detail}")


def run(*args):
    r = subprocess.run([sys.executable, str(tmp / "sync_shared.py"), *args], capture_output=True, text=True, cwd=tmp)
    return r.returncode, r.stdout


code, out = run("Plug")
expect("sync succeeds", code == 0, out)
expect("files are copied by path", (pl / "bin" / "tool").read_text() == "v1\n" and (pl / "policies" / "common.md").exists())
expect("README.md is not copied", not (pl / "README.md").exists())
reg = json.loads((pl / "policies" / "registry.json").read_text())
expect("own topic kept, shared topic merged with extend",
       reg["topics"]["own"]["origin"] == "plug" and reg["topics"]["common"]["origin"] == "shared"
       and reg["topics"]["common"]["paths"] == ["a/", "b/"] and reg["extend"], reg)
expect("manifest lists the copies", set(json.loads((pl / "shared.json").read_text())["files"])
       == {"bin/tool", "gone.txt", "policies/common.md"})
expect("--check is clean after a sync", run("--check", "Plug")[0] == 0)

(sh / "bin" / "tool").write_text("v2\n")
code, out = run("--check", "Plug")
expect("--check reports a copy behind shared/", code == 1 and "bin/tool" in out, out)

(pl / "bin" / "tool").write_text("edited in the plugin\n")
code, out = run("Plug")
expect("an edited copy is refused and nothing is copied", code == 1 and "edited in the plugin" in out
       and (pl / "bin" / "tool").read_text() == "edited in the plugin\n", out)

shutil.copy2(sh / "bin" / "tool", pl / "bin" / "tool")
m = json.loads((pl / "shared.json").read_text())
m["files"]["bin/tool"] = __import__("hashlib").sha256(b"v2\n").hexdigest()[:16]
(pl / "shared.json").write_text(json.dumps(m))
(sh / "gone.txt").unlink()
code, out = run("Plug")
expect("a file removed from shared/ loses its copy", code == 0 and not (pl / "gone.txt").exists(), out)

reg = json.loads((pl / "policies" / "registry.json").read_text())
reg["topics"]["common"] = {"file": "x.md", "summary": "clash", "origin": "plug"}
(pl / "policies" / "registry.json").write_text(json.dumps(reg))
code, out = run("Plug")
expect("an own topic named like a shared one is refused", code != 0, out)

print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
