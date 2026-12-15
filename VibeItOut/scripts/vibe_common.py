"""Shared plumbing of VibeItOut's `vio` commands (vibe.py, vibe_init.py, vibe_health.py, vibe_graduate.py):
errors, JSON output, git and the shared tools, the project (Proto) and the worktree status. It imports nothing
from its siblings, so there is no import cycle. Standard library only."""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"
SIO_DOCS = [sys.executable, str(ROOT / "lib" / "sio_docs.py")]
TIERS = ("definition", "specification", "implementation")
ITEM_TIERS = ("definition", "design", "specification")     # tiers of items and change records; design is optional
HEALTH_DEFAULTS = {
    "audit_every": 10, "churn_window": 40, "churn_hot_share": 0.25, "churn_hot_min": 5,
    "large_file_lines": 800, "large_red": 3, "dup_window": 6, "dup_amber": 5, "dup_red": 20,
    "todo_amber": 25, "todo_red": 75, "test_ratio_min": 0.25, "suspects_amber": 1,
    "unstable_changes": 5, "large_file_limits": {}, "untested_amber": 1, "dup_exclude": [],
}


class Refusal(Exception):
    """A refusal or a failed step: printed as {"error": …}, exit 1."""


class Usage(Exception):
    """Bad usage: printed as {"error": …}, exit 2."""


def emit(obj: dict) -> None:
    print(json.dumps(obj, indent=1, ensure_ascii=False))


# ---------------------------------------------------------------------------
# git and the shared tools
# ---------------------------------------------------------------------------

def run(cmd: list[str], cwd: Path | None = None, check: bool = True, timeout: int = 300) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True, timeout=timeout,
                       env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if check and r.returncode != 0:
        raise Refusal(f"{' '.join(cmd[:3])}…: {(r.stderr or r.stdout).strip()[-600:]}")
    return r


def ident(cwd: Path) -> list[str]:
    """A fallback identity only where git has none configured."""
    r = run(["git", "config", "user.email"], cwd, check=False)
    return [] if r.stdout.strip() else ["-c", "user.name=VibeItOut", "-c", "user.email=vibeitout@localhost"]


def git(cwd: Path, *args: str, check: bool = True) -> str:
    return run(["git", *ident(cwd), *args] if args and args[0] in ("commit", "commit-tree", "tag") else ["git", *args],
               cwd, check).stdout.strip()


def docs_tool(docs: Path, *args: str, check: bool = False) -> subprocess.CompletedProcess:
    return run([*SIO_DOCS, "--root", str(docs), *args], check=check)


def client(*args: str, timeout: int = 60) -> tuple[bool, dict]:
    """The issue client through this plugin's `vio` (the prototype shim): (ok, parsed JSON)."""
    try:
        r = run([str(ROOT / "bin" / "vio"), *args], check=False, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, {"error": str(e)}
    try:
        data = json.loads(r.stdout or "{}")
    except json.JSONDecodeError:
        data = {"error": (r.stderr or r.stdout).strip()[-300:]}
    return r.returncode == 0 and "error" not in data, data


# ---------------------------------------------------------------------------
# The project
# ---------------------------------------------------------------------------

class Proto:
    def __init__(self, main: Path):
        self.main = main
        self.manifest = json.loads((main / ".specitout" / "sdd.json").read_text())
        d = self.manifest.get("docs") or {}
        self.docs = (main / d.get("worktree", f"../{main.name}.docs")).resolve()
        self.branch = d.get("branch", "docs")
        self.name = self.manifest.get("project") or main.name

    @property
    def run_file(self) -> Path:
        return self.main / ".specitout" / "run.json"

    def run_state(self) -> dict:
        try:
            return json.loads(self.run_file.read_text())
        except (OSError, ValueError):
            return {"state": "stopped"}

    def save_run(self, st: dict) -> None:
        self.run_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.run_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(st, indent=1) + "\n")
        tmp.replace(self.run_file)

    @property
    def item_tiers(self) -> list[str]:
        """The item tiers this prototype has, in order (design only when it was made with one)."""
        have = (self.manifest.get("docs") or {}).get("tiers") or list(TIERS)
        return [t for t in ITEM_TIERS if t in have]

    def versions(self) -> dict:
        return {t: self.version(t) for t in self.item_tiers}

    def version(self, tier: str) -> str | None:
        p = self.docs / tier / "VERSION"
        return p.read_text().strip() if p.exists() else None

    def health_cfg(self) -> dict:
        h = self.manifest.get("health") or {}
        th = h.get("thresholds")
        return {**HEALTH_DEFAULTS, **(th if isinstance(th, dict) else {}),
                **{k: v for k, v in h.items() if k in HEALTH_DEFAULTS}}


def find_proto(start: Path | None = None) -> Proto:
    p = (start or Path.cwd()).resolve()
    for d in [p, *p.parents]:
        m = d / ".specitout" / "sdd.json"
        if m.exists():
            try:
                if json.loads(m.read_text()).get("kind") == "prototype":
                    return Proto(d)
            except ValueError:
                pass
            break
    # The docs worktree: its repository's main working tree holds the manifest.
    r = run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], p, check=False)
    if r.returncode == 0 and r.stdout.strip().endswith("/.git"):
        main = Path(r.stdout.strip()).parent
        m = main / ".specitout" / "sdd.json"
        if m.exists() and json.loads(m.read_text()).get("kind") == "prototype":
            return Proto(main)
    raise Refusal("not inside a VibeItOut prototype (no .specitout/sdd.json with kind prototype); "
                  "create one with `vio init --layout prototype` (the vibe-init skill)")


def dirty(cwd: Path) -> list[str]:
    # not git(): it strips the output, and with it the first line's leading status column
    out = run(["git", "status", "--porcelain", "--untracked-files=all"], cwd).stdout
    return [ln for ln in out.splitlines() if ln.strip()]


def source_record(n: int, title: str, text: str) -> str:
    return (f"---\nid: SRC-{n}\ntitle: {json.dumps(title)}\nrecorded: {dt.date.today().isoformat()}\n---\n\n"
            + "\n".join("> " + ln for ln in text.strip().splitlines()) + "\n")
