#!/usr/bin/env python3
"""Copy the files SpecItOut and VibeItOut share from shared/ into each plugin.

    sync_shared.py <plugin-dir>...            copy, merge the policy registry, rewrite <plugin>/shared.json
    sync_shared.py --check <plugin-dir>...    copy nothing; fail if a copy was edited or is behind shared/

shared/ is laid out like a plugin: shared/<path> is copied to <plugin>/<path>, except shared/README.md.
One file is merged, not copied: shared/policies/registry.json holds the shared policy topics, and each
plugin's policies/registry.json keeps its own topics (any `origin` other than "shared") beside them, plus
its `extend` rules, which add the plugin's guard patterns to a shared topic.

<plugin>/shared.json lists every copied file with its hash. A copy whose hash changed was edited in the
plugin; the sync refuses it (the edit belongs in shared/) instead of overwriting it.
Standard library only. Exit 1 on any failure.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent
SHARED = REPO / "shared"
REGISTRY = "policies/registry.json"
NOT_COPIED = {"README.md", REGISTRY}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def shared_files() -> dict[str, Path]:
    return {p.relative_to(SHARED).as_posix(): p for p in sorted(SHARED.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store" and not p.name.endswith(".pyc")
            and p.relative_to(SHARED).as_posix() not in NOT_COPIED}


def manifest(plugin: Path) -> dict:
    p = plugin / "shared.json"
    return json.loads(p.read_text()) if p.exists() else {"files": {}}


def merged_registry(plugin: Path) -> str:
    shared = json.loads((SHARED / REGISTRY).read_text())["topics"]
    cur = json.loads((plugin / REGISTRY).read_text())
    own = {k: v for k, v in cur["topics"].items() if v.get("origin") != "shared"}
    clash = sorted(set(own) & set(shared))
    if clash:
        raise SystemExit(f"{plugin.name}/{REGISTRY}: own topics {', '.join(clash)} are also shared topics")
    ext = cur.get("extend", {})
    unknown = sorted(set(ext) - set(shared))
    if unknown:
        raise SystemExit(f"{plugin.name}/{REGISTRY}: extend names topics that are not shared: {', '.join(unknown)}")
    topics = {}
    for k, v in shared.items():
        v = {**v, "origin": "shared"}
        for key, extra in (ext.get(k) or {}).items():
            v[key] = list(v.get(key) or []) + [x for x in extra if x not in (v.get(key) or [])]
        topics[k] = v
    out = {k: v for k, v in cur.items() if k != "topics"}
    out["topics"] = {**topics, **own}
    return json.dumps(out, indent=2) + "\n"


def problems(plugin: Path, check: bool) -> list[str]:
    errs = []
    files = shared_files()
    for rel, h in manifest(plugin).get("files", {}).items():
        p = plugin / rel
        if not p.exists():
            errs.append(f"{plugin.name}/{rel}: copy is missing")
        elif sha(p) != h:
            errs.append(f"{plugin.name}/{rel}: copy was edited in the plugin — make the change in shared/{rel}")
        elif check and rel in files and sha(files[rel]) != h:
            errs.append(f"{plugin.name}/{rel}: shared/{rel} changed — run sync_shared.py")
        elif check and rel not in files:
            errs.append(f"{plugin.name}/{rel}: no longer in shared/ — run sync_shared.py")
    if check:
        listed = manifest(plugin).get("files", {})
        errs += [f"{plugin.name}/{rel}: new in shared/ — run sync_shared.py" for rel in files if rel not in listed]
        if (plugin / REGISTRY).read_text() != merged_registry(plugin):
            errs.append(f"{plugin.name}/{REGISTRY}: not merged with shared/{REGISTRY} — run sync_shared.py")
    return errs


def sync(plugin: Path) -> int:
    old = manifest(plugin).get("files", {})
    out = {}
    for rel, src in shared_files().items():
        d = plugin / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, d)
        out[rel] = sha(d)
    for rel in set(old) - set(out):          # copied before, no longer shared
        (plugin / rel).unlink(missing_ok=True)
    (plugin / REGISTRY).write_text(merged_registry(plugin))
    (plugin / "shared.json").write_text(json.dumps({
        "_comment": "Files copied from ../shared by sync_shared.py. Never edit them here: change shared/<path> and "
                    "sync again (an edited copy is refused). policies/registry.json is merged, not copied: topics "
                    "with origin \"shared\" come from shared/; the others are this plugin's own.",
        "source": "../shared", "files": dict(sorted(out.items()))}, indent=1) + "\n")
    return len(out)


def main(argv: list[str]) -> int:
    check = "--check" in argv
    plugins = [REPO / a if not Path(a).is_absolute() else Path(a) for a in argv if a != "--check"]
    if not plugins:
        print(__doc__.strip().splitlines()[2].strip())
        return 2
    errs = [e for p in plugins for e in problems(p, check)]
    for e in errs:
        print("  FAIL", e)
    if errs:
        print(f"sync_shared: {len(errs)} problem(s)" + ("" if check else " — nothing copied"))
        return 1
    if not check:
        for p in plugins:
            print(f"sync_shared: {p.name} ← {sync(p)} shared files")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
