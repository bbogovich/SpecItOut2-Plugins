"""lifecycle_common — what every `sio` lifecycle command shares: the plugin paths (ROOT, TT, SIO, TEMPLATES),
running tools (run, docs, sio), the project (find_project, env, tier_roots, docs_root, is_prototype). It imports
nothing from its siblings, so there is no import cycle. Split out of lifecycle.py, which re-exports every name here."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TT = [sys.executable, str(ROOT / "lib" / "sio_docs.py")]
SIO = [str(ROOT / "bin" / "sio")]          # issue client calls pass through the dispatcher
TEMPLATES = ROOT / "templates"


def run(cmd: list[str], cwd: Path | None = None, check: bool = True) -> str:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise SystemExit(f"{' '.join(cmd[:4])}…: {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout


def docs(proj: Path, *args: str, check: bool = True) -> str:
    return run([*TT, "--root", str(proj), *args], check=check)


def sio(*args: str, check: bool = True) -> dict:
    out = run([*SIO, *args], check=check)
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return {"raw": out}


# ---------------------------------------------------------------------------
# env
# ---------------------------------------------------------------------------

def find_project(start: Path | None = None) -> Path:
    p = (start or Path.cwd()).resolve()
    for d in [p, *p.parents]:
        if (d / ".specitout" / "sdd.json").exists():
            return d
        if (d / ".specitout" / "docs.json").exists():
            # a prototype's docs worktree: the project is the main worktree of the same repository
            r = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=d,
                               capture_output=True, text=True)
            main = Path(r.stdout.strip()).parent if r.returncode == 0 and r.stdout.strip() else None
            if main and (main / ".specitout" / "sdd.json").exists():
                return main
    raise SystemExit("not inside a SpecItOut project (no .specitout/sdd.json); run the sdd-init skill")


def env(proj: Path) -> dict:
    m = json.loads((proj / ".specitout" / "sdd.json").read_text())
    kinds = m.get("kind") if isinstance(m.get("kind"), list) else [m.get("kind")]
    out = {"root": str(proj), "project": m.get("project"), "kind": kinds, "tiers": {}, "forge": m.get("forge"),
           "review": m.get("review", {}), "upstream": m.get("upstream", {}), "pin": m.get("specVersion"),
           "actor": os.environ.get("SPECITOUT_ACTOR"), "tool": {"sio-docs": " ".join(TT), "sio": SIO[0]}}
    for name, t in (m.get("tiers") or {}).items():
        repo = (proj / t.get("repository", ".")).resolve()
        ver = repo / t["version"] if t.get("version") else None
        out["tiers"][name] = {"repository": str(repo), "source": t.get("source"),
                              "version": ver.read_text().strip() if ver and ver.exists() else t.get("pin"),
                              "docs": t.get("docs"), "docsPrefix": t.get("docsPrefix", "")}
    return out


# ---------------------------------------------------------------------------
# where the documents are (used by the change workflow and the context bundle)
# ---------------------------------------------------------------------------

def tier_roots(proj: Path) -> list[Path]:
    return [Path(t["repository"]) for t in env(proj)["tiers"].values() if (Path(t["repository"]) / ".specitout/docs.json").exists()] or [proj]


def docs_root(proj: Path) -> Path:
    """Where the project's documents are: the project, or (a prototype) its docs worktree."""
    return tier_roots(proj)[0]


def is_prototype(proj: Path) -> bool:
    return "prototype" in env(proj)["kind"]
