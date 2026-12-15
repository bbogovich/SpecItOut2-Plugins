#!/usr/bin/env python3
"""Build the three plugins for distribution into release/ (git-ignored).

    python3 build.py          (or ./build.sh)

The plugin folders hold only each plugin's own sources. Everything a plugin ships besides those is added
here, in a staging folder, never in the source tree:

- SpecItOut and VibeItOut get the files in shared/ (laid out like a plugin; shared/README.md is not shipped).
  shared/ names SpecItOut's commands (sio, sio-docs, sio-policy, sio-cost, sio-delegate). VibeItOut's are vio,
  vio-docs, …: its copy has bin/sio-* renamed to bin/vio-* and the command names substituted in every text file
  except templates/ (project scaffolds that SpecItOut's init and VibeItOut's graduation also write into SpecItOut
  repositories; VibeItOut's prototype init substitutes its own copies).
  shared/policies/registry.json holds the shared policy topics and is merged with the plugin's own
  policies/registry.json (its own topics, plus `extend` rules that add guard patterns to a shared topic).
  A plugin file that is also in shared/ is an error: each file has one home.
- SIO-Vault is independent and standalone: it gets nothing from shared/.
- Each plugin's scripts/build_*.py then runs inside the staging folder: it bundles the Python runtime
  (runtime/ → lib/specitout), generates skills and agents where the plugin has generators, checks, and
  smoke-tests bin/. The plugin's tests/ run against the staged plugin; then tests/ and the build script are
  removed and `claude plugin validate --strict` checks what remains.

Release: release/<plugin>/<version>/ (version from the plugin's .claude-plugin/plugin.json).
- A version already released with identical contents is kept; with different contents the build fails
  (bump the version: installs are cached by version, so a changed plugin under an old version never reaches
  anyone).
- release/<plugin>/current links to the version just built (for PATH links such as ~/.local/bin).
- release/.claude-plugin/marketplace.json (from marketplace.json at the repository root) lists the versions
  just built; register release/ as the `specitout-plugins` marketplace.

Nothing is moved into release/ unless every plugin builds, tests and validates. Standard library only.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent
RELEASE = REPO / "release"
STAGING = RELEASE / ".staging"
RUNTIME = REPO / "runtime"
SHARED = REPO / "shared"
REGISTRY = "policies/registry.json"
SHARED_NOT_SHIPPED = {"README.md", REGISTRY}
EXAMPLES = REPO.parent / "Proposals" / "NewFormats"

# plugin id → (source folder, takes shared/, build script in scripts/)
PLUGINS = {
    "sio-vault": ("SIO-Vault", False, "build_sio_vault.py"),
    "specitout": ("SpecItOut", True, "build_plugin.py"),
    "vibeitout": ("VibeItOut", True, "build_vibeitout.py"),
}
# the command prefix a plugin's copy of shared/ names (shared/ itself says sio)
COMMANDS = {"specitout": "sio", "vibeitout": "vio"}
# a command name: sio, sio-docs, sio-policy, sio-cost, sio-delegate — also after `\b` in a regex and as bin/sio;
# not sio-vault (SIO-Vault's), sio_docs or sio.py (modules), or `import sio`
CMD_NAME = re.compile(r"(?<!import )(?:(?<![\w.-])|(?<=\\b))sio(?=(?:-(?:docs|policy|cost|delegate))?(?![\w-]|\.\w))")
KEEP_NAMES = ("templates/",)
PASSAGE_PLUGINS = ("specitout", "vibeitout")      # names `<!-- only: NAME -->` may carry
ONLY_OPEN = re.compile(r"<!-- only: ([^ ]*) -->")
ONLY_CLOSE = "<!-- /only -->"


def rename_commands(rel: str, data: bytes, prefix: str) -> tuple[str, bytes]:
    """A shared file as a plugin whose commands start with `prefix` ships it."""
    if prefix == "sio":
        return rel, data
    m = re.fullmatch(r"bin/sio(-(?:docs|policy|cost|delegate))?", rel)
    if m:
        rel = f"bin/{prefix}{m.group(1) or ''}"
    if rel.startswith(KEEP_NAMES):
        return rel, data
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return rel, data
    return rel, CMD_NAME.sub(prefix, text).encode("utf-8")


def select_passages(rel: str, text: str, plugin: str) -> str:
    """A shared Markdown file as `plugin` ships it: a passage between `<!-- only: NAME -->` and `<!-- /only -->`
    stays, without its marker lines, only in plugin NAME and is dropped elsewhere. An unknown name, a nested,
    a stray closing or an unclosed marker is an error naming the file (R-PLUG-003 C7)."""
    out, name, opened = [], None, 0
    for n, line in enumerate(text.split("\n"), 1):
        m = ONLY_OPEN.fullmatch(line.strip())
        if m:
            if name is not None:
                raise ValueError(f"{rel}:{n}: `only` passage inside the one opened at line {opened}")
            if m.group(1) not in PASSAGE_PLUGINS:
                raise ValueError(f"{rel}:{n}: unknown plugin `{m.group(1)}` in an `only` marker")
            name, opened = m.group(1), n
        elif line.strip() == ONLY_CLOSE:
            if name is None:
                raise ValueError(f"{rel}:{n}: `<!-- /only -->` without an opening marker")
            name = None
        elif name is None or name == plugin:
            out.append(line)
    if name is not None:
        raise ValueError(f"{rel}:{opened}: `only: {name}` passage never closed")
    return "\n".join(out)


def junk(rel: str) -> bool:
    parts = rel.split("/")
    return "__pycache__" in parts or parts[-1] == ".DS_Store" or rel.endswith(".pyc")


def files(base: Path) -> dict[str, Path]:
    return {p.relative_to(base).as_posix(): p for p in sorted(base.rglob("*"))
            if p.is_file() and not junk(p.relative_to(base).as_posix())}


def merge_registry(own: dict, shared: dict, plugin: str) -> dict:
    """The plugin's own registry with the shared topics merged in (origin "shared")."""
    topics_shared = shared["topics"]
    clash = sorted(set(own["topics"]) & set(topics_shared))
    if clash:
        raise ValueError(f"{plugin}: own policy topics also in shared/: {', '.join(clash)}")
    ext = own.get("extend", {})
    unknown = sorted(set(ext) - set(topics_shared))
    if unknown:
        raise ValueError(f"{plugin}: `extend` names topics that are not shared: {', '.join(unknown)}")
    merged = {}
    for k, v in topics_shared.items():
        v = {**v, "origin": "shared"}
        for key, extra in (ext.get(k) or {}).items():
            v[key] = list(v.get(key) or []) + [x for x in extra if x not in (v.get(key) or [])]
        merged[k] = v
    out = {k: v for k, v in own.items() if k != "topics"}
    out["topics"] = {**merged, **{k: {**v, "origin": plugin} for k, v in own["topics"].items()}}
    return out


def assemble(plugin: str, src: Path, use_shared: bool, out: Path, shared: Path = SHARED) -> None:
    own = files(src)
    prefix = COMMANDS.get(plugin, "sio")
    extra: dict[str, Path] = {}
    if use_shared:
        extra = {rename_commands(r, b"", prefix)[0]: p for r, p in files(shared).items() if r not in SHARED_NOT_SHIPPED}
        clash = sorted(set(own) & set(extra))
        if clash:
            raise ValueError(f"{plugin}: in both {src.name}/ and shared/ (one home each): {', '.join(clash[:8])}"
                             + (" …" if len(clash) > 8 else ""))
    for rel, p in own.items():
        d = out / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, d)
    for p in extra.values():
        rel, data = rename_commands(p.relative_to(shared).as_posix(), p.read_bytes(), prefix)
        if rel.endswith(".md") and not rel.startswith(KEEP_NAMES):
            data = select_passages(rel, data.decode("utf-8"), plugin).encode("utf-8")
        d = out / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, d)                     # keeps the mode
        d.write_bytes(data)
    if use_shared:
        reg = merge_registry(json.loads((src / REGISTRY).read_text()), json.loads((shared / REGISTRY).read_text()),
                             plugin)
        (out / REGISTRY).write_text(rename_commands("policies/registry.json", (json.dumps(reg, indent=2) + "\n").encode(),
                                                    prefix)[1].decode())


def strip(out: Path) -> None:
    """Remove what is not distributed: tests, the build script, caches."""
    shutil.rmtree(out / "tests", ignore_errors=True)
    for p in (out / "scripts").glob("build_*.py"):
        p.unlink()
    for p in sorted(out.rglob("*"), reverse=True):
        rel = p.relative_to(out).as_posix()
        if p.is_dir() and p.name == "__pycache__":
            shutil.rmtree(p)
        elif p.is_file() and junk(rel):
            p.unlink()


def same_tree(a: Path, b: Path) -> bool:
    fa, fb = files(a), files(b)
    return fa.keys() == fb.keys() and all(
        fa[r].read_bytes() == fb[r].read_bytes() and os.access(fa[r], os.X_OK) == os.access(fb[r], os.X_OK) for r in fa)


def run(cmd: list[str], cwd: Path, env: dict | None = None) -> tuple[int, str]:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env, timeout=900)
    return r.returncode, (r.stdout + r.stderr).strip()


def main() -> int:
    errs: list[str] = []

    def fail(msg: str) -> None:
        errs.append(msg)
        print("  FAIL", msg)

    for t in sorted((REPO / "tests").glob("test_*.py")):           # the build's own tests
        code, out = run([sys.executable, str(t)], REPO)
        print(("PASS " if code == 0 else "FAIL ") + t.relative_to(REPO).as_posix())
        if code:
            print(out[-1500:])
            return 1

    shutil.rmtree(STAGING, ignore_errors=True)
    STAGING.mkdir(parents=True)
    versions = {}
    for plugin, (folder, use_shared, _) in PLUGINS.items():
        versions[plugin] = json.loads((REPO / folder / ".claude-plugin" / "plugin.json").read_text())["version"]
        try:
            assemble(plugin, REPO / folder, use_shared, STAGING / plugin)
        except ValueError as e:
            fail(str(e))
    if errs:
        return 1

    env = {**os.environ, "SPECITOUT_EXAMPLES": os.environ.get("SPECITOUT_EXAMPLES", str(EXAMPLES))}
    for plugin, (_, _, script) in PLUGINS.items():
        stage = STAGING / plugin
        code, out = run([sys.executable, str(stage / "scripts" / script), "--runtime", str(RUNTIME)], stage, env)
        print(out.splitlines()[-1] if out else f"{plugin}: build script printed nothing")
        if code:
            print(out[-2000:])
            fail(f"{plugin}: scripts/{script} failed")
            continue
        for t in sorted((stage / "tests").glob("test_*.py")):
            code, out = run([sys.executable, str(t)], stage, env)
            print(("PASS " if code == 0 else "FAIL ") + f"{plugin}/tests/{t.name}")
            if code:
                print(out[-1500:])
                fail(f"{plugin}: tests/{t.name}")
    if errs:
        print(f"build: {len(errs)} problem(s) — staged plugins left in {STAGING.relative_to(REPO)} for inspection")
        return 1

    have_claude = shutil.which("claude") is not None
    for plugin in PLUGINS:
        stage = STAGING / plugin
        strip(stage)
        if have_claude:
            code, out = run(["claude", "plugin", "validate", ".", "--strict"], stage)
            print(("VALID " if code == 0 else "INVALID ") + plugin)
            if code:
                print(out[-1500:])
                fail(f"{plugin}: claude plugin validate --strict")
    if not have_claude:
        print("  note: claude not on PATH — plugins not validated")

    plan = {}
    for plugin, version in versions.items():
        dst = RELEASE / plugin / version
        if dst.exists():
            if same_tree(STAGING / plugin, dst):
                plan[plugin] = "unchanged"
            else:
                fail(f"{plugin} {version} is already released with different contents — bump the version in "
                     f"{PLUGINS[plugin][0]}/.claude-plugin/plugin.json (and its CHANGELOG)")
        else:
            plan[plugin] = "new"
    if errs:
        print(f"build: {len(errs)} problem(s) — nothing released; staged plugins left in {STAGING.relative_to(REPO)}")
        return 1

    for plugin, version in versions.items():
        dst = RELEASE / plugin / version
        if plan[plugin] == "new":
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(STAGING / plugin), str(dst))
        cur = RELEASE / plugin / "current"
        if cur.is_symlink() or cur.exists():
            cur.unlink()
        cur.symlink_to(version)
        print(f"release: {plugin} {version} ({plan[plugin]})")
    shutil.rmtree(STAGING, ignore_errors=True)

    mp = json.loads((REPO / "marketplace.json").read_text())
    by_name = {p["name"]: p for p in mp["plugins"]}
    missing = sorted(set(PLUGINS) - set(by_name))
    if missing:
        print(f"  FAIL marketplace.json has no entry for {', '.join(missing)}")
        return 1
    mp["plugins"] = [{**by_name[n], "source": f"./{n}/{versions[n]}"} for n in PLUGINS]
    (RELEASE / ".claude-plugin").mkdir(exist_ok=True)
    (RELEASE / ".claude-plugin" / "marketplace.json").write_text(json.dumps(mp, indent=2) + "\n")
    if have_claude:
        code, out = run(["claude", "plugin", "validate", "."], RELEASE)
        print("VALID marketplace" if code == 0 else f"marketplace: {out[-500:]}")
        if code:
            return 1
    print(f"build: OK — {', '.join(f'{p} {v}' for p, v in versions.items())} in {RELEASE.relative_to(REPO)}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
