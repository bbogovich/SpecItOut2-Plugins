"""Projects: which project(s) a note belongs to (VP-6).

A note names its projects in front matter as a list of project ids (lowercase slugs):

    projects: [specitout, sio-vault]

The ids are defined in the vault's project inventory, `<projectsDir>/projects.md`, a table of
`| id | name | aliases | description |`. Projects are specific metadata, kept apart from
keywords: a keyword is a topic scope, a project is ownership. The index stores them in the
`projects` table (and `nodes.projects` as a JSON list); `--project a,b` keeps notes in any
of the named projects.

At index time a note's projects are, in order: its `projects:` list; its legacy `project:`
value; its tags that are inventory ids; the folder it is filed under (`Projects/<X>/…`, `Memory/<x>/…`). Ids are slugs, so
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


def note_projects(frontmatter: dict, rel_path: str, cfg: dict | None = None, tags=None,
                  inventory_ids=None) -> list[str]:
    """The projects a note belongs to, as the index records them: `projects:`, else `project:`, else its tags
    that are inventory ids followed by its folder's project (R-VAULT-022.C11). The folder is kept beside the tags:
    a note under `Projects/BusyMind/` tagged `#specitout` belongs to both, not to specitout alone."""
    fm = frontmatter or {}
    listed = normalise(fm.get("projects")) or normalise(fm.get("project"))
    if listed:
        return listed
    return list(dict.fromkeys([*from_tags(tags, inventory_ids), *from_folder(rel_path, cfg)]))


def from_tags(tags, inventory_ids) -> list[str]:
    """R-VAULT-022.C11 (#41): a note tagged `#mockitdown` without `projects:` belongs to that project when the
    inventory defines the id (VP-32: such notes were missing from `--project mockitdown`)."""
    if not tags or not inventory_ids:
        return []
    return [t for t in dict.fromkeys(slug(t) for t in tags) if t in inventory_ids]


def inventory_ids(cfg: dict) -> set[str]:
    return {r["id"] for r in load_inventory(cfg)} if isinstance(cfg, dict) and cfg.get("vault") else set()


# ── the inventory note ───────────────────────────────────────────────────────


def inventory_path(cfg: dict) -> str:
    return os.path.join(cfg.get("projectsDir") or "Projects", INVENTORY_NAME)


_HEADER = re.compile(r"(?m)^\|\s*id\s*\|([^\n]*)$")
_COLUMNS = ("name", "aliases", "description")
# R-VAULT-022.C9 (#40): optional columns naming the projects a `--project` scope follows.
_FOLLOW = {"predecessor": "predecessor", "predecessors": "predecessor", "related": "related"}


def load_inventory(cfg: dict) -> list[dict]:
    """Rows of the inventory table: id, name, aliases, description, and the optional `predecessor` and
    `related` columns (lists of project ids). Columns are read by the header's names; a table without a
    header row is read as `| id | name | aliases | description |`. Missing note → []."""
    path = os.path.join(cfg["vault"], inventory_path(cfg))
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return []
    header = _HEADER.search(text)
    names = list(_COLUMNS)
    if header:
        names = [c.strip().lower() for c in header.group(1).rstrip().rstrip("|").split("|")]
    out = []
    for m in _ROW.finditer(text):
        pid = m.group(1)
        if pid == "id":
            continue
        cells = [c.strip() for c in m.group(2).rstrip().rstrip("|").split("|")]
        by_name = dict(zip(names, cells))
        row = {"id": pid, "name": by_name.get("name", ""), "aliases": normalise(by_name.get("aliases", "")),
               "description": by_name.get("description", "")}
        for col, key in _FOLLOW.items():
            if col in by_name:
                row[key] = [i for i in normalise(by_name[col]) if i != pid]
        out.append(row)
    return out


def followed(ids: list[str], inventory: list[dict]) -> list[str]:
    """R-VAULT-022.C9: the `predecessor` and `related` projects of the named ones (one step, resolved to
    inventory ids), not themselves named; sorted."""
    aliases = alias_map(inventory)
    rows = {r["id"]: r for r in inventory}
    out = set()
    for pid in ids:
        row = rows.get(pid) or {}
        for other in [*row.get("predecessor", []), *row.get("related", [])]:
            out.add(aliases.get(other, other))
    return sorted(out - set(ids))


def mention_terms(ids: list[str], inventory: list[dict]) -> list[str]:
    """The words a text names the projects by: each id, its name and its aliases (R-VAULT-010.C8)."""
    rows = {r["id"]: r for r in inventory}
    out = []
    for pid in ids:
        row = rows.get(pid) or {}
        for t in [pid, row.get("name") or "", *row.get("aliases", [])]:
            if t and t not in out:
                out.append(t)
    return out


def mention_pattern(terms: list[str]):
    """A case-insensitive pattern matching any of `terms` as whole words; `-`, `_`, `.` or a space between
    a term's parts match each other (`hack-cad`, `hack cad`)."""
    parts = []
    for t in terms:
        bits = [re.escape(b) for b in re.split(r"[-_.\s]+", t.strip()) if b]
        if bits:
            parts.append(r"[-_.\s]?".join(bits))
    if not parts:
        return None
    return re.compile(r"(?<![a-z0-9])(?:" + "|".join(parts) + r")(?![a-z0-9])", re.I)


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


def scope_with_followed(value, cfg: dict | None = None, strict: bool = False) -> tuple[list[str], list[str]]:
    """R-VAULT-022.C9: (the named projects, the projects they follow). `strict` follows none."""
    ids = normalise(value)
    if not ids or not (isinstance(cfg, dict) and cfg.get("vault")):
        return ids, []
    inv = load_inventory(cfg)
    named = resolve(ids, alias_map(inv))
    return named, ([] if strict else followed(named, inv))


def keyword_project_warning(db, keywords: list[str], cfg: dict | None = None) -> str | None:
    """R-VAULT-006.C10: a carried `--keyword` that is also a project id (carried as one, or an inventory id or
    alias) runs as given, with a warning naming `--project`."""
    if not keywords:
        return None
    aliases = alias_map(load_inventory(cfg)) if isinstance(cfg, dict) and cfg.get("vault") else {}
    hits = []
    for kw in keywords:
        try:
            carried_id = db.get("SELECT 1 AS x FROM projects WHERE project = ? LIMIT 1", kw)
        except Exception:  # an index from before the projects table
            carried_id = None
        if carried_id or kw in aliases:
            hits.append(aliases.get(kw, kw))
    if not hits:
        return None
    flags = " ".join(f"--project {p}" for p in dict.fromkeys(hits))
    return (f"'{', '.join(dict.fromkeys(hits))}' is also a project id: --keyword scopes by topic keyword; "
            f"to scope by project, use {flags}.")


def unregistered_projects(db, cfg: dict | None, samples: int = 3) -> list[dict]:
    """R-VAULT-022.C10: each id notes carry that the inventory does not define as a project id, with its note
    count and up to `samples` paths; most notes first."""
    inv = load_inventory(cfg) if isinstance(cfg, dict) and cfg.get("vault") else []
    known = {r["id"] for r in inv}
    out = []
    for pid, n in sorted(carried(db).items(), key=lambda kv: (-kv[1], kv[0])):
        if pid in known:
            continue
        paths = [r["path"] for r in db.all("SELECT path FROM projects WHERE project = ? ORDER BY path LIMIT ?",
                                           pid, samples)]
        out.append({"id": pid, "notes": n, "sample": paths})
    return out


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
