#!/usr/bin/env python3
"""Build and check the VaultItOut plugin.

    build_vaultitout.py [--runtime ../runtime] [--check-only]

VaultItOut is the only owner of the vault in the SpecItOut plugins: its skills (vault-query, vault-capture,
vault-maintain), agents (vault-librarian, vault-scribe, vault-curator), policies (vault-retrieval,
vault-capture), hooks and commands (sio-vault, vg, vault-policy) live here and nowhere else. SpecItOut and
VibeItOut rely on it being enabled.

Only the vault client's Python package is copied, from the repository's runtime/ (the single Python source):
specitout/__init__.py, specitout/config.py and specitout/vault/ → lib/specitout, hashes in shared.json.

1. Verifies every copied file still has its recorded hash (a local edit is refused).
2. Unless --check-only, copies afresh and rewrites shared.json.
3. Smoke-tests bin/ and the hook. Standard library only. Exit 1 on any failure.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNTIME_FILES = ["specitout/__init__.py", "specitout/config.py"]
RUNTIME_TREES = ["specitout/vault", "specitout/hosts"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def walk(base: Path) -> list[Path]:
    return sorted(p for p in base.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                  and p.name != ".DS_Store" and not p.name.endswith(".pyc"))


def copy(rt: Path) -> dict:
    files: dict[str, dict] = {}
    shutil.rmtree(ROOT / "lib" / "specitout", ignore_errors=True)
    rels = list(RUNTIME_FILES) + [p.relative_to(rt).as_posix() for t in RUNTIME_TREES for p in walk(rt / t)]
    for rel in rels:
        d = ROOT / "lib" / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(rt / rel, d)
        files[f"lib/{rel}"] = {"source": sha(rt / rel), "copy": sha(d)}
    return {"_comment": "The vault client copied from runtime/ by scripts/build_vaultitout.py. Never edit it here.",
            "source": os.path.relpath(rt, ROOT), "copied": dt.date.today().isoformat(),
            "files": dict(sorted(files.items()))}


def verify(man: dict) -> list[str]:
    errs = []
    for rel, h in man.get("files", {}).items():
        p = ROOT / rel
        if not p.exists():
            errs.append(f"{rel}: missing — rerun with --from")
        elif sha(p) != h["copy"]:
            errs.append(f"{rel}: edited in VaultItOut — change it in SpecItOut-Plugin and re-copy")
    for p in [*(ROOT / "skills").glob("*/SKILL.md"), *(ROOT / "agents").glob("*.md"), *(ROOT / "policies").glob("*.md")]:
        if "sio-policy" in p.read_text():
            errs.append(f"{p.relative_to(ROOT)}: refers to sio-policy, which is SpecItOut's")
    return errs


def smoke() -> list[str]:
    errs = []
    for cmd in (["bin/sio-vault", "stats"], ["bin/vg", "stats"]):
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
    ap.add_argument("--runtime", default=str(ROOT.parent / "runtime"))
    ap.add_argument("--check-only", action="store_true")
    a = ap.parse_args()
    mp = ROOT / "shared.json"
    if not a.check_only:
        mp.write_text(json.dumps(copy(Path(a.runtime).resolve()), indent=1) + "\n")
    errs = verify(json.loads(mp.read_text()) if mp.exists() else {"files": {}}) + smoke()
    for e in errs:
        print("FAIL", e)
    print("OK" if not errs else f"{len(errs)} failure(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
