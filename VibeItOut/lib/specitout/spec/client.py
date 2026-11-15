"""Spec client — return only the parts of the specification a task needs.

`changes` is the reason this exists (process/clients.md#how-changes-works): advancing an
implementation's pinned spec version reads the global change history, selects the
versions in range, and returns the affected pages with their revision rows — never the
whole specification, and not even the pages' bodies. The agent then fetches only what
its work touches.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from ..issues.model import IssueError

CHANGE_HISTORY = "meta/change-history.md"
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
REQ_HEADING = re.compile(r"^### (R-[A-Z]+-\d+)\b")


def version_key(v: str) -> tuple[int, ...]:
    if not SEMVER.match(v or ""):
        raise IssueError(f"not a major.minor.patch version: {v!r}")
    return tuple(int(x) for x in v.split("."))


def resolve_spec_dir(explicit: str | None = None, project: str | None = None) -> Path:
    """--spec, then SPECITOUT_SPEC, then the project's .specitout/sdd.json `spec` key."""
    if explicit or os.environ.get("SPECITOUT_SPEC"):
        d = Path(os.path.expanduser(explicit or os.environ["SPECITOUT_SPEC"])).resolve()
    else:
        from ..issues import gitops
        root = gitops.toplevel(Path(project or os.getcwd()))
        sdd = root / ".specitout" / "sdd.json"
        if not sdd.exists():
            raise IssueError(f"{root} is not configured for SpecItOut (no .specitout/sdd.json); "
                             "pass --spec <path to the specification's docs/ directory>")
        rel = json.loads(sdd.read_text()).get("spec") or "../SpecItOut-Specification/docs"
        d = (root / rel).resolve()
    if not (d / CHANGE_HISTORY).exists():
        raise IssueError(f"{d} does not look like a specification docs/ directory (no {CHANGE_HISTORY})")
    return d


# ── reference specifications (R-WS-007, process/clients.md#spec-client--sio-spec) ──

ALIAS = re.compile(r"^[A-Z][A-Za-z0-9]*$")
_ALIAS_PREFIX = re.compile(r"^([A-Z][A-Za-z0-9]*):(.+)$")


def split_alias(text: str) -> tuple[str | None, str]:
    """`CallSheet:app/x.md#r-cs-001` → ("CallSheet", "app/x.md#r-cs-001"); anything else → (None, text).

    A reference specification is cited as `<Name>:<page>#<r-id>` (style guide, cross-specification
    references) and read with `sio spec requirement <Name>:<R-ID>` or `page <Name>:<page>`.
    """
    m = _ALIAS_PREFIX.match(text or "")
    return (m.group(1), m.group(2)) if m else (None, text)


def _project_root(project: str | None) -> Path:
    from ..issues import gitops
    return gitops.toplevel(Path(os.path.expanduser(project or os.getcwd())))


def _manifest(root: Path) -> dict:
    sdd = root / ".specitout" / "sdd.json"
    if not sdd.exists():
        raise IssueError(f"{root} is not configured for SpecItOut (no .specitout/sdd.json), "
                         "so it declares no reference specifications")
    try:
        doc = json.loads(sdd.read_text())
    except json.JSONDecodeError as err:
        raise IssueError(f"{sdd} is not valid JSON: {err}") from None
    return doc if isinstance(doc, dict) else {}


def references(project: str | None = None) -> dict:
    """The project's declared reference specifications, each resolved and checked for presence.

    `references` replaced the provisional `dependencies` key (R-WS-007); a manifest still using
    the old key is reported rather than read, so the rename is not silently skipped.
    """
    root = _project_root(project)
    doc = _manifest(root)
    out = []
    for entry in doc.get("references") or []:
        if not isinstance(entry, dict):
            continue
        name, rel = entry.get("name"), entry.get("spec")
        d = (root / rel).resolve() if isinstance(rel, str) and rel else None
        out.append({"name": name, "spec": rel, "version": entry.get("version"),
                    "path": str(d) if d else None,
                    "present": bool(d and (d / CHANGE_HISTORY).exists()),
                    "valid_name": bool(isinstance(name, str) and ALIAS.match(name))})
    result = {"project": str(root), "count": len(out), "references": out}
    if "dependencies" in doc:
        result["legacy_dependencies"] = ("this manifest still declares the provisional `dependencies` key; "
                                         "rename it to `references` (R-WS-007)")
    return result


def resolve_reference(alias: str, project: str | None = None) -> tuple[Path, dict]:
    """The docs/ directory a `references` alias names, and its manifest entry.

    An unknown alias is an error naming the alias; a reference missing at its declared path is an
    error naming the path (process/clients.md).
    """
    root = _project_root(project)
    doc = _manifest(root)
    entries = [e for e in doc.get("references") or [] if isinstance(e, dict)]
    entry = next((e for e in entries if e.get("name") == alias), None)
    if entry is None:
        known = ", ".join(sorted(str(e.get("name")) for e in entries)) or "none"
        hint = ("; this manifest still uses the provisional `dependencies` key — rename it to `references`"
                if "dependencies" in doc else "")
        raise IssueError(f"unknown reference specification {alias!r}: {root}/.specitout/sdd.json "
                         f"declares no such name under `references` (declared: {known}){hint}")
    rel = entry.get("spec")
    if not isinstance(rel, str) or not rel:
        raise IssueError(f"reference specification {alias!r} has no `spec` path in {root}/.specitout/sdd.json")
    d = (root / rel).resolve()
    if not d.exists():
        raise IssueError(f"reference specification {alias!r} is missing at its declared path: {d}")
    if not (d / CHANGE_HISTORY).exists():
        raise IssueError(f"reference specification {alias!r} at {d} does not look like a specification "
                         f"docs/ directory (no {CHANGE_HISTORY})")
    return d, {"name": alias, "version": entry.get("version"), "path": str(d)}


# ── parsing ─────────────────────────────────────────────────────────────────

def _front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 4)
    if end == -1:
        return {}, text
    fm = {}
    for line in text[4:end].splitlines():
        if ":" in line and not line.startswith((" ", "\t")):
            k, _, v = line.partition(":")
            fm[k.strip()] = v.strip()
    nl = text.find("\n", end + 1)
    return fm, text[nl + 1:] if nl != -1 else ""


def _unfenced(lines: list[str]) -> list[bool]:
    """True for each line that is outside fenced code."""
    out, fence = [], None
    for line in lines:
        mk = FENCE.match(line)
        if fence:
            if mk and mk.group(1)[0] == fence[0] and len(mk.group(1)) >= len(fence):
                fence = None
            out.append(False)
            continue
        if mk:
            fence = mk.group(1)
            out.append(False)
            continue
        out.append(True)
    return out


def _table_rows(text: str, start: int = 0) -> list[list[str]]:
    """Rows of the first markdown table at or after `start`, header row dropped."""
    rows = []
    for line in text[start:].splitlines():
        s = line.strip()
        if not s.startswith("|"):
            if rows:
                break
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            continue
        rows.append(cells)
    return rows[1:]


def _revision_rows(text: str) -> list[dict]:
    m = re.search(r"^## Revision history\s*$", text, re.M)
    if not m:
        return []
    return [{"version": r[0], "date": r[1] if len(r) > 1 else "", "change": r[2] if len(r) > 2 else ""}
            for r in _table_rows(text, m.end()) if r and SEMVER.match(r[0])]


def _change_history(spec: Path) -> list[dict]:
    text = (spec / CHANGE_HISTORY).read_text()
    m = re.search(r"^\| *Version *\|", text, re.M)
    if not m:
        raise IssueError(f"{CHANGE_HISTORY} has no change history table")
    rows = []
    for r in _table_rows(text, m.start()):
        if len(r) >= 3 and SEMVER.match(r[0]):
            rows.append({"version": r[0], "date": r[1], "pages": re.findall(r"`([^`]+)`", r[2]),
                         "summary": r[3] if len(r) > 3 else ""})
    return rows


# ── operations ──────────────────────────────────────────────────────────────

def version(spec: Path) -> dict:
    vfile = spec.parent / "VERSION"
    v = vfile.read_text().strip() if vfile.exists() else None
    return {"version": v, "spec": str(spec)}


def changes(spec: Path, from_v: str, to_v: str) -> dict:
    lo, hi = version_key(from_v), version_key(to_v)
    if lo > hi:
        raise IssueError(f"{from_v} is newer than {to_v}")
    selected = [r for r in _change_history(spec) if lo < version_key(r["version"]) <= hi]
    pages: dict[str, dict] = {}
    for row in selected:
        for path in row["pages"]:
            if path in pages:
                continue
            file = spec / path
            if not file.exists():
                pages[path] = {"path": path, "title": None, "missing": True, "revisions": []}
                continue
            text = file.read_text()
            fm, _ = _front_matter(text)
            revs = [r for r in _revision_rows(text) if lo < version_key(r["version"]) <= hi]
            pages[path] = {"path": path, "title": fm.get("title"), "status": fm.get("status"),
                           "spec_version": fm.get("spec_version"), "revisions": revs}
    return {"from": from_v, "to": to_v,
            "versions": [{"version": r["version"], "date": r["date"], "summary": r["summary"]} for r in selected],
            "count": len(pages), "pages": sorted(pages.values(), key=lambda p: p["path"])}


def _requirement_block(body: str, rid: str) -> str | None:
    lines = body.splitlines()
    live = _unfenced(lines)
    start = None
    for i, (line, ok) in enumerate(zip(lines, live)):
        if not ok:
            continue
        mm = REQ_HEADING.match(line)
        if start is None:
            if mm and mm.group(1) == rid:
                start = i
        elif re.match(r"^#{1,3} ", line) or line.strip() == "---":
            return "\n".join(lines[start:i]).rstrip() + "\n"
    return "\n".join(lines[start:]).rstrip() + "\n" if start is not None else None


# Requirement headings, e.g. "### R-APP-005 — …"
REQUIREMENT_RE = re.compile(r"^#+\s+(R-[A-Z]+-\d+)\b", re.MULTILINE)


def _pages(spec: Path, area: str | None = None) -> list[Path]:
    files = sorted(spec.rglob("*.md"))
    if area:
        files = [f for f in files if f.relative_to(spec).parts[0] == area]
    return files


def pages(spec: Path, area: str | None = None) -> dict:
    """Every page, with its area and requirement IDs — the picker's source.

    Someone filing an implementation issue usually cannot name the spec page it concerns
    from memory, so the app offers the hierarchy to choose from (R-ISSUE-008 still
    requires the reference). Summaries only: no page bodies.
    """
    out = []
    for file in _pages(spec, area):
        rel = file.relative_to(spec).as_posix()
        fm, body = _front_matter(file.read_text())
        out.append({"path": rel,
                    "area": rel.split("/")[0] if "/" in rel else "",
                    "title": fm.get("title"), "status": fm.get("status"),
                    "spec_version": fm.get("spec_version"),
                    "requirements": REQUIREMENT_RE.findall(body)})
    return {"count": len(out), "spec": str(spec), "pages": out}


def page(spec: Path, path: str, section: str | None = None) -> dict:
    # A spec-ref's anchor (`page#r-ws-007`) names the section when none is given, so a
    # reference can be read exactly as it is written.
    base, _, anchor = path.partition("#")
    if section is None and re.fullmatch(r"r-[a-z]+-\d+", anchor or ""):
        section = anchor.upper()
    file = (spec / base).resolve()
    if spec not in file.parents or not file.exists():
        raise IssueError(f"no such page in the specification: {path}")
    text = file.read_text()
    fm, body = _front_matter(text)
    out = {"path": file.relative_to(spec).as_posix(), "title": fm.get("title"),
           "status": fm.get("status"), "spec_version": fm.get("spec_version")}
    if section:
        block = _requirement_block(body, section)
        if block is None:
            raise IssueError(f"{section} is not defined on {out['path']}")
        out["section"] = section
        out["content"] = block
    else:
        out["content"] = body
    return out


def requirement(spec: Path, rid: str) -> dict:
    for file in _pages(spec):
        _, body = _front_matter(file.read_text())
        block = _requirement_block(body, rid)
        if block is not None:
            return {"id": rid, "path": file.relative_to(spec).as_posix(), "content": block}
    raise IssueError(f"requirement {rid} is not defined anywhere in the specification")


def search(spec: Path, term: str, area: str | None = None, limit: int = 50) -> dict:
    """Matching pages with the headings and lines that matched — not page bodies."""
    if area and area not in ("app", "process", "meta"):
        raise IssueError("area must be app, process or meta")
    needle = term.lower()
    results = []
    for file in _pages(spec, area):
        fm, body = _front_matter(file.read_text())
        lines = body.splitlines()
        heading, hits = None, []
        for line, ok in zip(lines, _unfenced(lines)):
            if ok and line.startswith("#"):
                heading = line.lstrip("#").strip()
            if needle in line.lower():
                hits.append({"heading": heading, "line": line.strip()[:200]})
        if hits or needle in (fm.get("title") or "").lower():
            results.append({"path": file.relative_to(spec).as_posix(), "title": fm.get("title"),
                            "hits": len(hits), "matches": hits[:5]})
    results.sort(key=lambda r: -r["hits"])
    return {"term": term, "count": len(results), "results": results[:limit]}
