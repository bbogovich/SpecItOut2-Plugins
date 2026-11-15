"""Docs client — `sio docs page` (R-DOC-012, process/clients.md#docs-client-sio-docs).

An implementation project's documentation site lives on its `docs` branch. An agent
resolving an issue anchored there reads one section of one page, from the branch, without a
checkout: the page is read as a single blob with `git show <commit>:docs/<page>`, so whatever
branch the project has checked out is irrelevant and no other page is ever read.

`--ref` reads the page as it was at a recorded `docs-commit`; the default is the branch tip —
the local `docs` branch, else `origin/docs`. The result always carries the commit it was read
from, so an agent can compare the anchored text with the tip to see whether it has moved.
"""

from __future__ import annotations

import re
from pathlib import Path

from ..issues import gitops
from ..issues.model import IssueError, valid_page
from ..spec.client import _front_matter, _unfenced

DOCS_BRANCH = "docs"
DOCS_DIR = "docs"
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")


def _commit(repo: Path, ref: str | None) -> tuple[str, str]:
    """(the ref as asked for, the full commit it names)."""
    candidates = [ref] if ref else [DOCS_BRANCH, f"origin/{DOCS_BRANCH}"]
    for cand in candidates:
        full = gitops.git(repo, "rev-parse", "--verify", "--quiet", f"{cand}^{{commit}}", check=False)
        if full:
            return cand, full
    if ref:
        raise IssueError(f"{ref!r} is not a commit in {repo}: pass the docs-commit recorded on the anchor")
    raise IssueError(f"{repo} has no {DOCS_BRANCH!r} branch (local or origin): an implementation project's "
                     "documentation site lives there (meta/style-guide.md)")


def _heading_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("`", "")).strip().lower()


def _section(body: str, heading: str) -> str | None:
    """From the heading named `heading` up to the next heading at its level or above.
    Matched on the heading's text, ignoring case, backticks and runs of spaces."""
    want = _heading_text(heading.lstrip("#"))
    lines = body.splitlines()
    live = _unfenced(lines)
    start = level = None
    for i, (line, ok) in enumerate(zip(lines, live)):
        if not ok:
            continue
        mh = HEADING.match(line)
        if not mh:
            continue
        if start is None:
            if _heading_text(mh.group(2)) == want:
                start, level = i, len(mh.group(1))
        elif len(mh.group(1)) <= level:
            return "\n".join(lines[start:i]).rstrip() + "\n"
    return "\n".join(lines[start:]).rstrip() + "\n" if start is not None else None


def _title(fm: dict, body: str) -> str | None:
    if fm.get("title"):
        return fm["title"]
    for line, ok in zip(body.splitlines(), _unfenced(body.splitlines())):
        mh = HEADING.match(line) if ok else None
        if mh and len(mh.group(1)) == 1:
            return mh.group(2)
    return None


def page(repo: Path, path: str, section: str | None = None, ref: str | None = None) -> dict:
    """One page, or one section of it, from the `docs` branch (or `ref`)."""
    path = valid_page(path)
    asked, commit = _commit(repo, ref)
    blob = f"{commit}:{DOCS_DIR}/{path}"
    kind = gitops.git(repo, "cat-file", "-t", blob, check=False)
    if kind != "blob":
        raise IssueError(f"no page {path!r} in {DOCS_DIR}/ at {asked} ({commit[:7]})")
    text = gitops.git(repo, "show", blob) + "\n"
    fm, body = _front_matter(text)
    out = {"page": path, "ref": asked, "docs_commit": commit, "title": _title(fm, body)}
    if section:
        block = _section(body, section)
        if block is None:
            raise IssueError(f"no section {section!r} on {path} at {asked} ({commit[:7]})")
        out["section"] = section
        out["content"] = block
    else:
        out["content"] = body
    return out
