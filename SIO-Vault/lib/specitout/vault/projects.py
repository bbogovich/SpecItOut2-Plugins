"""Projects: which project(s) a note belongs to (VP-6).

A note names its projects in front matter as a list of project ids (lowercase slugs):

    projects: [specitout, sio-vault]

The ids are defined in the vault's project inventory, `<projectsDir>/projects.md`, a table of
`| id | name | aliases | description |`. Projects are specific metadata, kept apart from
keywords: a keyword is a topic scope, a project is ownership. The index stores them in the
`projects` table (and `nodes.projects` as a JSON list); `--project a,b` keeps notes in any
of the named projects.

At index time a note's projects are, in order: its `projects:` list; its legacy `project:`
value; the folder it is filed under (`Projects/<X>/…`, `Memory/<x>/…`). Ids are slugs, so
`SpecItOut` and `specitout` are the same project. The inventory is not needed to index; it
is what `vg projects` lists, what an unknown id is checked against, and what `vg projects
backfill` uses to resolve aliases and to infer projects from tags and keywords.
"""

from __future__ import annotations

import json
import os
import re

from .jscompat import js_str, truthy

INVENTORY_NAME = "projects.md"
_ID = r"[a-z0-9][a-z0-9._-]*"
_ROW = re.compile(r"(?m)^\|\s*(" + _ID + r")\s*\|([^\n]*)$")


def slug(value) -> str:
    s = js_str(value).strip().lower()
    s = re.sub(r"['\"`]", "", s)
    s = re.sub(r"[^a-z0-9._]+", "-", s)
    return re.sub(r"\A[-.]+|[-.]+\Z", "", s)


def normalise(value) -> list[str]:
    """A front-matter value or a `--project` argument → unique slugs, in order. Accepts a list,
    a scalar, or a comma-separated string."""
    if value is None or not truthy(value):
        return []
    items = value if isinstance(value, list) else [value]
    out = []
    for entry in items:
        if isinstance(entry, bool) or not isinstance(entry, (str, int, float)):
            continue
        for part in js_str(entry).split(","):
            s = slug(part)
            if s and s not in out:
                out.append(s)
    return out


def from_folder(rel_path: str, cfg: dict | None = None) -> list[str]:
    """`Projects/<X>/…` or `Memory/<x>/…` → [slug(X)]; a note directly in those folders has none."""
    cfg = cfg or {}
    parts = rel_path.replace(os.sep, "/").split("/")
    roots = {cfg.get("projectsDir") or "Projects", cfg.get("memoryDir") or "Memory"}
    if len(parts) >= 3 and parts[0] in roots:
        s = slug(parts[1])
        return [s] if s else []
    return []


def note_projects(frontmatter: dict, rel_path: str, cfg: dict | None = None) -> list[str]:
    """The projects a note belongs to, as the index records them."""
    fm = frontmatter or {}
    return normalise(fm.get("projects")) or normalise(fm.get("project")) or from_folder(rel_path, cfg)


# ── the inventory note ───────────────────────────────────────────────────────


def inventory_path(cfg: dict) -> str:
    return os.path.join(cfg.get("projectsDir") or "Projects", INVENTORY_NAME)


def load_inventory(cfg: dict) -> list[dict]:
    """Rows of the inventory table: id, name, aliases, description. Missing note → []."""
    path = os.path.join(cfg["vault"], inventory_path(cfg))
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return []
    out = []
    for m in _ROW.finditer(text):
        pid = m.group(1)
        if pid == "id":
            continue
        cells = [c.strip() for c in m.group(2).rstrip().rstrip("|").split("|")]
        cells += [""] * (3 - len(cells))
        out.append({"id": pid, "name": cells[0], "aliases": normalise(cells[1]), "description": cells[2]})
    return out


def alias_map(inventory: list[dict]) -> dict[str, str]:
    """slug of any id, name or alias → the project id."""
    out: dict[str, str] = {}
    for row in inventory:
        for key in [row["id"], slug(row["name"]), *row["aliases"]]:
            if key:
                out.setdefault(key, row["id"])
    return out


def resolve(ids: list[str], aliases: dict[str, str]) -> list[str]:
    out = []
    for i in ids:
        r = aliases.get(i, i)
        if r not in out:
            out.append(r)
    return out


def unregistered(cfg: dict, ids: list[str]) -> list[str]:
    """Ids not defined (as id, name or alias) by the inventory; [] when there is no inventory yet."""
    inv = load_inventory(cfg)
    if not inv or not ids:
        return []
    aliases = alias_map(inv)
    return [i for i in ids if i not in aliases]


# ── the session's project (VP-7) ─────────────────────────────────────────────

_SUFFIX = re.compile(r"-(?:specification|definition|prototype|plugins)\Z")
NONE = "none"   # `--project none`: deliberately no project, no inference


def infer_from_cwd(cfg: dict, cwd: str | None = None) -> dict:
    """The project the session works in: walk up from the working directory (CLAUDE_PROJECT_DIR when
    set), and at each folder try its `.specitout/sdd.json` project name and the folder name, with and
    without a -Specification/-Definition/-Prototype suffix, against the inventory's ids, names and
    aliases. → {"project": id, "from": folder} | {"inProject": folder} (a repo, but no match) | {}."""
    inv = load_inventory(cfg)
    if not inv:
        return {}
    aliases = alias_map(inv)
    start = os.path.abspath(cwd or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    home = os.path.expanduser("~")
    marker = None
    d = start
    while d and d != home and d != os.path.dirname(d):
        names = []
        try:
            with open(os.path.join(d, ".specitout", "sdd.json"), encoding="utf-8") as fh:
                names.append(json.load(fh).get("project") or "")
        except (OSError, ValueError, AttributeError):
            pass
        names.append(os.path.basename(d))
        for name in names:
            s = slug(name)
            for cand in (s, _SUFFIX.sub("", s)):
                if cand in aliases:
                    return {"project": aliases[cand], "from": d}
        if marker is None and (os.path.isdir(os.path.join(d, ".specitout")) or os.path.exists(os.path.join(d, ".git"))):
            marker = d
        d = os.path.dirname(d)
    return {"inProject": marker} if marker else {}


# ── the index ────────────────────────────────────────────────────────────────


def write_index(db, rel_path: str, ids: list[str]) -> None:
    db.run("DELETE FROM projects WHERE path = ?", rel_path)
    for pid in ids:
        db.run("INSERT OR IGNORE INTO projects (path, project) VALUES (?, ?)", rel_path, pid)


def carried(db) -> dict[str, int]:
    return {r["project"]: r["c"] for r in db.all("SELECT project, COUNT(*) AS c FROM projects GROUP BY project")}


def paths_in(db, ids: list[str]) -> set[str]:
    if not ids:
        return set()
    marks = ", ".join("?" for _ in ids)
    return {r["path"] for r in db.all(f"SELECT DISTINCT path FROM projects WHERE project IN ({marks})", *ids)}


def unknown_project_error(db, value, cfg: dict | None = None):
    """An id that is neither carried by an indexed note nor defined by the inventory (id, name or alias) is an
    error naming the nearest ids. An inventory project without notes is not an error (VP-13): the scoped query
    returns nothing and `empty_project_hint` says why."""
    wanted = normalise(value)
    if not wanted:
        return None
    counts = carried(db)
    aliases = alias_map(load_inventory(cfg)) if isinstance(cfg, dict) and cfg.get("vault") else {}
    for pid in wanted:
        if pid not in counts and pid not in aliases:
            from .query import nearest_keywords
            known = {**counts, **{a: 0 for a in aliases}}
            return {"error": f"unknown project '{pid}'", "nearest": nearest_keywords(pid, known) if known else [],
                    "hint": "Project ids are listed by `vg projects` (the inventory is Projects/projects.md)."}
    return None


def resolve_scope(value, cfg: dict | None = None) -> list[str]:
    """`--project` values → inventory ids (an alias or a project's name names its id)."""
    ids = normalise(value)
    if not ids or not (isinstance(cfg, dict) and cfg.get("vault")):
        return ids
    return resolve(ids, alias_map(load_inventory(cfg)))


def empty_project_hint(db, ids: list[str]) -> str | None:
    """VP-13: for scoped projects no note carries yet, say so (and how many notes carry the id as a tag)."""
    counts = carried(db)
    empty = [p for p in ids if not counts.get(p)]
    if not empty:
        return None
    parts = []
    for pid in empty:
        tagged = db.get("SELECT COUNT(DISTINCT path) AS c FROM tags WHERE tag = ?", pid)["c"]
        parts.append(f"project '{pid}' has no notes yet" + (f"; {tagged} note(s) carry the tag #{pid} "
                     f"(record the project on them: `vg projects backfill`)" if tagged else ""))
    return "; ".join(parts) + ". Retry without --project to search the whole vault."


# ── vg projects ──────────────────────────────────────────────────────────────


def listing(db, cfg: dict) -> dict:
    inv = load_inventory(cfg)
    counts = carried(db)
    known = {r["id"] for r in inv}
    rows = [{**r, "notes": counts.get(r["id"], 0)} for r in inv]
    unregistered = sorted(({"id": k, "notes": v} for k, v in counts.items() if k not in known),
                          key=lambda r: (-r["notes"], r["id"]))
    out = {"inventory": inventory_path(cfg), "count": len(rows), "projects": rows, "unregistered": unregistered}
    if not inv:
        out["hint"] = (f"No inventory at {inventory_path(cfg)}: create it with a table "
                       "`| id | name | aliases | description |` so project ids are defined in one place.")
    elif unregistered:
        out["hint"] = ("Notes carry project ids the inventory does not define: add them to the inventory "
                       "(or as an alias of an existing project), or correct the notes with `vg projects backfill`.")
    return out


def _fm_ids(fm: dict, key: str) -> list[str]:
    return normalise(fm.get(key))


def backfill_plan(db, cfg: dict) -> dict:
    """Dry run: every writable note whose `projects:` would change, with the reason for each id.
    Sources, in order: `projects:` (kept), legacy `project:`, folder, then tags and keywords that
    name a project in the inventory. Ids resolve through the inventory's names and aliases."""
    from ..config import is_read_only_path
    from .frontmatter import parse_note

    inv = load_inventory(cfg)
    aliases = alias_map(inv)
    known = {r["id"] for r in inv}
    inv_rel = inventory_path(cfg)
    changes, unresolved = [], {}
    for row in db.all("SELECT path FROM nodes ORDER BY path"):
        rel = row["path"]
        if rel == inv_rel or is_read_only_path(rel, cfg):
            continue
        try:
            with open(os.path.join(cfg["vault"], rel), encoding="utf-8") as fh:
                fm = parse_note(fh.read())["frontmatter"]
        except OSError:
            continue
        current = _fm_ids(fm, "projects")
        reasons: dict[str, list[str]] = {}

        def add(ids, why):
            for pid in resolve(ids, aliases):
                reasons.setdefault(pid, [])
                if why not in reasons[pid]:
                    reasons[pid].append(why)

        add(current, "projects")
        add(_fm_ids(fm, "project"), "project field")
        add(from_folder(rel, cfg), "folder")
        if known:
            tagged = [t for t in normalise(fm.get("tags")) + normalise(fm.get("keywords")) if aliases.get(t) in known]
            add(tagged, "tag/keyword")
        proposed = list(reasons)
        legacy = "project" in fm
        if proposed == current and not legacy:
            continue
        if not proposed and not legacy:
            continue
        for pid in proposed:
            if known and pid not in known:
                unresolved[pid] = unresolved.get(pid, 0) + 1
        changes.append({"path": rel, "current": current, "proposed": proposed,
                        "reasons": {k: v for k, v in reasons.items()}, "dropLegacy": legacy})
    return {"inventory": inv_rel, "changes": len(changes), "unregistered": dict(sorted(unresolved.items())),
            "notes": changes,
            "hint": "Review, edit `proposed` (or delete entries), then `vg projects backfill --apply <file>`."}


def apply_plan(cfg: dict, plan_path: str) -> dict:
    """Write `projects:` (and drop legacy `project:`) for every entry of a reviewed plan."""
    from .capture import CaptureError, _assert_writable, _reindex
    from .edit import _stamp_updated, read_file_text
    from .frontmatter import FM_RE
    from .meta import _set_field

    with open(plan_path, encoding="utf-8") as fh:
        plan = json.load(fh)
    entries = plan.get("notes") if isinstance(plan, dict) else plan
    written, skipped = [], []
    for e in entries or []:
        rel = e.get("path")
        ids = normalise(e.get("proposed"))
        abs_path = os.path.join(cfg["vault"], rel or "")
        if not rel or not os.path.isfile(abs_path):
            skipped.append({"path": rel, "reason": "not found"})
            continue
        try:
            _assert_writable(rel, cfg)
        except CaptureError as err:
            skipped.append({"path": rel, "reason": str(err)})
            continue
        text = read_file_text(abs_path)
        if not FM_RE.match(text):
            skipped.append({"path": rel, "reason": "no front matter"})
            continue
        new = _set_field(text, "projects", ids)
        if e.get("dropLegacy", True):
            new = _set_field(new, "project", [])
        if new == text:
            skipped.append({"path": rel, "reason": "unchanged"})
            continue
        with open(abs_path, "w", encoding="utf-8", newline="") as fh:
            fh.write(_stamp_updated(new))
        written.append(rel)
    reindexed = _reindex(cfg, written)["indexed"] if written else 0
    return {"written": len(written), "skipped": skipped, "reindexed": reindexed}
