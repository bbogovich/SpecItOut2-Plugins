"""Git mechanics for the `issues` branch.

The branch is orphan — it shares no history with the code, so a code checkout never
contains issue files and issue churn never appears in the code's log. It is worked
through a dedicated worktree OUTSIDE the project directory, so writing an issue never
touches the developer's own checkout (app/formats/local-issue-format.md#location).

The orphan branch is created with plumbing (mktree + commit-tree + update-ref) rather
than `checkout --orphan`, which would have to start from a working tree full of code
files and then remove them.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .model import IssueError

BRANCH = "issues"


def git(cwd: str | Path, *args: str, check: bool = True, input_text: str | None = None) -> str:
    try:
        proc = subprocess.run(
            ["git", *args], cwd=str(cwd), capture_output=True, text=True, input=input_text,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        )
    except FileNotFoundError as err:
        raise IssueError("git is not installed or not on PATH") from err
    if check and proc.returncode != 0:
        raise IssueError(f"git {' '.join(args)} failed: {proc.stderr.strip() or proc.stdout.strip()}")
    return proc.stdout.strip()


def toplevel(path: str | Path) -> Path:
    out = git(path, "rev-parse", "--show-toplevel", check=False)
    if not out:
        raise IssueError(f"{path} is not inside a git repository")
    return Path(out).resolve()


def _identity_args(repo: Path) -> list[str]:
    """Supply a fallback identity only when the repo has none configured."""
    if git(repo, "config", "user.email", check=False):
        return []
    return ["-c", "user.name=SpecItOut", "-c", "user.email=specitout@localhost"]


def branch_exists(repo: Path) -> bool:
    return bool(git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{BRANCH}", check=False))


def ensure_branch(repo: Path) -> None:
    if branch_exists(repo):
        return
    remote = git(repo, "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{BRANCH}", check=False)
    if remote:
        git(repo, "branch", "--track", BRANCH, f"origin/{BRANCH}")
        return
    empty_tree = git(repo, "mktree", input_text="")
    commit = git(repo, *_identity_args(repo), "commit-tree", empty_tree,
                 "-m", "Create orphan issues branch (SpecItOut issue history)")
    git(repo, "update-ref", f"refs/heads/{BRANCH}", commit, "")


def _worktree_for_branch(repo: Path) -> Path | None:
    out = git(repo, "worktree", "list", "--porcelain")
    current = None
    for line in out.splitlines():
        if line.startswith("worktree "):
            current = Path(line[len("worktree "):])
        elif line == f"branch refs/heads/{BRANCH}" and current is not None:
            return current.resolve()
    return None


def ensure_worktree(repo: Path, wt_path: Path) -> Path:
    """Return a worktree checked out on the issues branch, at wt_path."""
    ensure_branch(repo)
    git(repo, "worktree", "prune")
    existing = _worktree_for_branch(repo)
    wt_path = wt_path.resolve() if wt_path.exists() else wt_path
    if existing is not None:
        if existing == Path(wt_path).resolve():
            return existing
        raise IssueError(
            f"the {BRANCH!r} branch is already checked out at {existing}. SpecItOut only writes "
            f"issues through its own worktree ({wt_path}), never a developer checkout — "
            f"switch that checkout off {BRANCH!r} and retry.")
    wt_path.parent.mkdir(parents=True, exist_ok=True)
    git(repo, "worktree", "add", str(wt_path), BRANCH)
    return wt_path.resolve()


def commit(wt: Path, paths: list[str], message: str) -> str:
    git(wt, "add", "--", *paths)
    if not git(wt, "status", "--porcelain", "--", *paths, check=False):
        return ""
    # Hooks run: skipping a repository's hooks is not this tool's decision to make.
    git(wt, *_identity_args(wt), "commit", "--quiet", "-m", message, "--", *paths)
    return git(wt, "rev-parse", "HEAD")
