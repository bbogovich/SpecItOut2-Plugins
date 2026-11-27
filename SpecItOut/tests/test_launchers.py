#!/usr/bin/env python3
"""Launchers on the PATH: every bin/ launcher of every staged plugin (run by ../build.py in release/.staging,
where the plugins are siblings named by plugin id) runs through a symlink
(the ~/.local/bin case), scripts/route.sh picks VibeItOut's launcher in a prototype project and SpecItOut's
otherwise, and check_setup.sh --repair writes the same wrapper for every command and replaces stale symlinks.
Isolated HOME and projects in a temp dir."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT.parent
tmp = Path(tempfile.mkdtemp())
fails = 0


def expect(name, ok, detail=""):
    global fails
    if not ok:
        fails += 1
        print(f"FAIL {name}: {detail}")


# 1. Every launcher through a symlink in an unrelated directory.
links = tmp / "links"
links.mkdir()
for plugin in ("specitout", "vibeitout", "sio-vault"):
    bindir = REPO / plugin / "bin"
    if not bindir.is_dir():
        continue
    for f in sorted(bindir.iterdir()):
        if f.name.startswith("_") or not os.access(f, os.X_OK):
            continue
        link = links / f"{plugin}-{f.name}"
        link.symlink_to(f)
        r = subprocess.run([str(link), "--help"], capture_output=True, text=True, cwd=tmp, timeout=60)
        err = r.stderr + r.stdout
        expect(f"{plugin}/bin/{f.name} runs through a symlink", "_py.sh" not in err and "No such file" not in err,
               err.strip()[-200:])

# 2. route.sh picks the plugin by the nearest sdd.json.
route = ROOT / "scripts" / "route.sh"
projects = {"proto": "prototype", "impl": "implementation"}
for name, kind in projects.items():
    (tmp / name / ".specitout").mkdir(parents=True)
    (tmp / name / ".specitout" / "sdd.json").write_text(json.dumps({"name": name, "kind": kind}))
    (tmp / name / "deep" / "er").mkdir(parents=True)
(tmp / "none").mkdir()
env = {**os.environ, "SIO_ROUTE_PRINT": "1"}
env.pop("SPECITOUT_VIBEITOUT_ROOT", None)


def routed(cwd, cmd="sio", extra=None):
    r = subprocess.run([str(route), cmd], capture_output=True, text=True, cwd=cwd, env={**env, **(extra or {})})
    return r.returncode, Path(r.stdout.strip()).resolve() if r.returncode == 0 else r.stderr


for cmd in ("sio", "sio-docs", "sio-policy", "sio-cost"):
    vcmd = "vio" + cmd[3:]
    expect(f"{cmd} in a prototype goes to VibeItOut's {vcmd}", routed(tmp / "proto" / "deep" / "er", cmd)[1] == (REPO / "vibeitout" / "bin" / vcmd).resolve(),
           routed(tmp / "proto" / "deep" / "er", cmd))
    expect(f"{cmd} in an implementation goes to SpecItOut", routed(tmp / "impl", cmd)[1] == (ROOT / "bin" / cmd).resolve(),
           routed(tmp / "impl", cmd))
expect("outside any project goes to SpecItOut", routed(tmp / "none")[1] == (ROOT / "bin" / "sio").resolve(), routed(tmp / "none"))
# A docs worktree (only .specitout/docs.json) takes its kind from the repository it is a worktree of.
for name in ("proto", "impl"):
    g = ["git", "-C", str(tmp / name)]
    subprocess.run(g + ["init", "-q", "-b", "main"], check=True)
    subprocess.run(g + ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "init"], check=True)
    subprocess.run(g + ["worktree", "add", "-q", "-b", "docs", str(tmp / f"{name}.docs")], check=True)
    (tmp / f"{name}.docs" / ".specitout").mkdir()
    (tmp / f"{name}.docs" / ".specitout" / "docs.json").write_text("{}")
    (tmp / f"{name}.docs" / "docs" / "x").mkdir(parents=True)
expect("a prototype's docs worktree goes to VibeItOut",
       routed(tmp / "proto.docs" / "docs" / "x")[1] == (REPO / "vibeitout" / "bin" / "vio").resolve(), routed(tmp / "proto.docs"))
expect("an implementation's docs worktree goes to SpecItOut",
       routed(tmp / "impl.docs")[1] == (ROOT / "bin" / "sio").resolve(), routed(tmp / "impl.docs"))
(tmp / "loose" / ".specitout").mkdir(parents=True)
(tmp / "loose" / ".specitout" / "docs.json").write_text("{}")
expect("docs.json outside any git repository goes to SpecItOut", routed(tmp / "loose")[1] == (ROOT / "bin" / "sio").resolve(),
       routed(tmp / "loose"))

code, err = routed(tmp / "proto", extra={"SPECITOUT_VIBEITOUT_ROOT": str(tmp / "missing")})
expect("an explicit VibeItOut root that lacks the command falls back to the sibling", code == 0, err)

# 3. check_setup.sh --repair: same wrapper for every command, stale symlinks replaced, then clean.
home = tmp / "home"
(home / ".local" / "bin").mkdir(parents=True)
(home / ".local" / "bin" / "sio-docs").symlink_to(ROOT / "bin" / "sio-docs")
setup = ROOT / "scripts" / "check_setup.sh"
henv = {**os.environ, "HOME": str(home), "PATH": "/usr/bin:/bin"}
r = subprocess.run(["sh", str(setup), "--host", "qwen", str(tmp / "none")], capture_output=True, text=True, env=henv)
expect("a stale symlink is reported", "~/.local/bin/sio-docs stale" in r.stdout, r.stdout)
subprocess.run(["sh", str(setup), "--repair", "--host", "qwen", str(tmp / "none")], capture_output=True, text=True, env=henv)
for cmd in ("sio", "sio-docs", "sio-policy", "sio-cost"):
    e = home / ".local" / "bin" / cmd
    expect(f"~/.local/bin/{cmd} is a route.sh wrapper", e.is_file() and not e.is_symlink()
           and f'scripts/route.sh" {cmd} "$@"' in e.read_text(), e.read_text() if e.exists() else "missing")
r = subprocess.run(["sh", str(setup), "--host", "qwen", str(tmp / "none")], capture_output=True, text=True, env=henv)
expect("after repair no ~/.local/bin entry is reported", "~/.local/bin/" not in r.stdout, r.stdout)
r = subprocess.run([str(home / ".local" / "bin" / "sio-policy"), "list"], capture_output=True, text=True,
                   cwd=tmp / "proto", env={k: v for k, v in env.items() if k != "SIO_ROUTE_PRINT"})
expect("a written wrapper runs VibeItOut's vio-policy in a prototype", r.returncode == 0, (r.stderr or r.stdout)[-200:])

print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
