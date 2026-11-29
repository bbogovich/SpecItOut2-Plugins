#!/usr/bin/env python3
"""Build and check the SIO-Vault plugin.

    scripts/build_sio_vault.py --runtime <repo>/runtime

Run by ../build.py inside the staged plugin (release/.staging/sio-vault), never in the source tree. SIO-Vault
is independent: it can be used without SpecItOut or VibeItOut and takes nothing from the repository's shared/.

SIO-Vault is the only owner of the vault in the SpecItOut plugins: its skills (vault-query, vault-capture,
vault-maintain), agents (vault-librarian, vault-scribe, vault-curator), policies (vault-retrieval,
vault-capture), hooks and commands (sio-vault, vg, vault-policy) live here and nowhere else. SpecItOut and
VibeItOut rely on it being enabled.

Only the vault client's Python package is copied, from the repository's runtime/ (the single Python source):
specitout/__init__.py, specitout/config.py, specitout/vault/, specitout/hosts/ and specitout/ref/ (the book
reference client, sio-ref) → lib/specitout.

1. Bundles those files from --runtime.
2. Checks that no skill, agent or policy refers to sio-policy (SpecItOut's), and smoke-tests bin/ and the hook.
Standard library only. Exit 1 on any failure.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNTIME_FILES = ["specitout/__init__.py", "specitout/config.py"]
RUNTIME_TREES = ["specitout/vault", "specitout/hosts", "specitout/ref"]


def walk(base: Path) -> list[Path]:
    return sorted(p for p in base.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                  and p.name != ".DS_Store" and not p.name.endswith(".pyc"))


def bundle(rt: Path) -> int:
    shutil.rmtree(ROOT / "lib" / "specitout", ignore_errors=True)
    rels = list(RUNTIME_FILES) + [p.relative_to(rt).as_posix() for t in RUNTIME_TREES for p in walk(rt / t)]
    for rel in rels:
        d = ROOT / "lib" / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(rt / rel, d)
    return len(rels)


def verify() -> list[str]:
    errs = []
    for p in [*(ROOT / "skills").glob("*/SKILL.md"), *(ROOT / "agents").glob("*.md"), *(ROOT / "policies").glob("*.md")]:
        if "sio-policy" in p.read_text():
            errs.append(f"{p.relative_to(ROOT)}: refers to sio-policy, which is SpecItOut's")
    return errs


def smoke() -> list[str]:
    errs = []
    for cmd in (["bin/sio-vault", "stats"], ["bin/vg", "stats"], ["bin/sio-ref", "stats"]):
        r = subprocess.run([str(ROOT / cmd[0]), *cmd[1:]], capture_output=True, text=True, timeout=30)
        try:
            json.loads(r.stdout)
        except Exception:
            errs.append(f"{' '.join(cmd)}: no JSON ({r.stderr.strip()[-200:]})")
    r = subprocess.run([str(ROOT / "bin/vault-policy")], capture_output=True, text=True)
    if r.returncode or "vault" not in r.stdout:
        errs.append("bin/vault-policy failed")
    r = subprocess.run([sys.executable, str(ROOT / "scripts/vault_hook.py"), "session-start"],
                       input="{}", capture_output=True, text=True, timeout=30)
    try:
        ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        if "notes" not in ctx or "UNAVAILABLE" in ctx:
            errs.append("session-start hook: vault unavailable")
    except Exception:
        errs.append(f"session-start hook: bad output {r.stdout[:200]!r}")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runtime", required=True, help="the repository's runtime/")
    a = ap.parse_args()
    n = bundle(Path(a.runtime).resolve())
    errs = verify() + smoke()
    for e in errs:
        print("FAIL", e)
    version = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())["version"]
    print(f"sio-vault {version}: {n} runtime files bundled — OK" if not errs else f"{len(errs)} failure(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
