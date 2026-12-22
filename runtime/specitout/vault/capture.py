"""Write side of the vault graph.

Invariants, whichever skill or agent triggered a write:
  1. Read-only areas (SAP/*) are never written.
  2. Every new note carries the full semantic frontmatter.
  3. The note is indexed as part of the same operation.
"""

from __future__ import annotations

import json
import os
import re

from ..config import is_read_only_path
from .db import open_db
from .frontmatter import (
    clamp_weight, parse_note, replace_frontmatter, serialize_frontmatter, strip_wikilink, utf16_key,
)
from .indexer import index_vault
from .jscompat import UNDEF, coalesce, js_str, local_date, local_time_hhmm, trim, trim_end, truthy
from .projects import inventory_path, normalise as normalise_projects, unregistered as unregistered_projects
from .query import resolve_path
from .semantics import (
    DEFAULT_CONFIDENCE, NOTE_TYPES, RELATES_TO_MAX_WEIGHT, STATUSES, inverse_rel, normalize_rel, rel_weight,
)

MEMORY_TYPES = {"memory", "decision"}


class CaptureError(Exception):
    pass


def slugify(text) -> str:
    s = js_str(text).lower()
    s = re.sub(r"['\"`]", "", s)
    s = re.sub(r"[^a-z0-9]+", "-", s)
    s = re.sub(r"\A-+|-+\Z", "", s)
    return s[:72]


def today() -> str:
    return local_date()


def route_note(type_, project, slug, cfg) -> str:
    filename = f"{slug}.md"
    if type_ in MEMORY_TYPES:
        if truthy(project):
            return os.path.join(cfg["memoryDir"], slugify(project), filename)
        return os.path.join(cfg["memoryDir"], filename)
    if type_ == "daily":
        return os.path.join(cfg["dailyDir"], filename)
    return os.path.join(cfg["inboxDir"], filename)


def _assert_writable(rel_path, cfg):
    if is_read_only_path(rel_path, cfg):
        raise CaptureError(
            f"Refusing to write {rel_path}: path is under a read-only prefix "
            f"({', '.join(cfg['readOnlyPrefixes'])}). Mirrored content must be changed at its source.")


def _write_file(cfg, rel_path, contents):
    _assert_writable(rel_path, cfg)
    abs_path = os.path.join(cfg["vault"], rel_path)
    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    with open(abs_path, "w", encoding="utf-8", newline="") as fh:
        fh.write(contents)
    return abs_path


def _reindex(cfg, rel_paths):
    return index_vault(cfg, paths=rel_paths, quiet=True)


NO_KEYWORDS_WARNING = ("No keywords: this note is invisible to every --keyword-scoped query. "
                       "Add them with `vg meta <note> --add-keywords K[,K]`, picking from KEYWORDS.md.")


def _existing_path(db, value):
    """The stored path of the note `value` names, or None. Unlike resolve_path there is no
    fuzzy fallback: a link target either names a note or it does not (R-VAULT-039)."""
    raw = trim(re.sub(r"\A\[\[|\]\]\Z", "", js_str(value)))
    if not raw:
        return None
    with_ext = raw if raw.endswith(".md") else f"{raw}.md"
    for sql, arg in (("SELECT path FROM nodes WHERE path = ?", with_ext),
                     ("SELECT path FROM nodes WHERE path LIKE ? ORDER BY LENGTH(path) LIMIT 1", f"%/{with_ext}"),
                     ("SELECT path FROM nodes WHERE LOWER(title) = ? LIMIT 1", raw.lower())):
        row = db.get(sql, arg)
        if row:
            return row["path"]
    return None


def check_link_targets(cfg, links, allow_dangling=False):
    """Refuse, before anything is written, a link whose target is no note in the vault
    (R-VAULT-039): almost always a mistyped slug or a shell that ate `$VAR`. A deliberate
    forward reference passes with --allow-dangling."""
    if allow_dangling or not links:
        return
    import difflib
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        missing = [l["target"] for l in links if _existing_path(db, l["target"]) is None]
        if not missing:
            return
        slugs = sorted({re.sub(r"\.md\Z", "", r["path"].split("/")[-1]) for r in db.all("SELECT path FROM nodes")})
    finally:
        db.close()
    target = js_str(missing[0])
    near = difflib.get_close_matches(target.lower(), slugs, 5, 0.4)
    raise CaptureError(
        f"link target '{target}' is not a note in the vault"
        + (f" (nearest: {', '.join(near)})" if near else "")
        + ". Nothing was written. Fix the target, or pass --allow-dangling for a deliberate forward reference.")


def _g(d, k):
    v = d.get(k)
    return None if v is UNDEF else v


def _resolved_targets(cfg, targets) -> list[str]:
    """Stored paths of the notes `targets` name; names that match no note are left out."""
    if not targets:
        return []
    try:
        db = open_db(cfg["db"], readonly=True, create=False)
    except Exception:
        return []
    try:
        return [p for p in (_existing_path(db, t) for t in targets) if p]
    finally:
        db.close()


# ── capture: general note ────────────────────────────────────────────────────


def capture_note(cfg, inp: dict) -> dict:
    if not truthy(_g(inp, "title")):
        raise CaptureError("capture requires a title")
    type_ = _normalize_type(_g(inp, "type"))
    slug = slugify(inp["slug"]) if truthy(_g(inp, "slug")) else slugify(inp["title"])
    explicit = _g(inp, "path")
    # R-VAULT-016.C7 (#41): a project id is no keyword; refused before anything else is looked at.
    keywords = _normalize_keywords(_g(inp, "keywords"))
    _refuse_project_keywords(cfg, keywords)
    links = _normalize_links(_g(inp, "links"))
    check_link_targets(cfg, links, truthy(_g(inp, "allowDangling")))
    projects, inferred = _projects_for(cfg, _g(inp, "project"), [l["target"] for l in links])
    rel_path = explicit if explicit is not None else route_note(type_, projects[0] if projects else None, slug, cfg)
    _assert_writable(rel_path, cfg)

    origin = _origin_folder(cfg, projects, inferred)
    tags = _normalize_tags([*(_g(inp, "tags") or []), *([origin] if origin else [])], type_, projects)
    # Keywords are not guessed from the text. Without any, tags that are vocabulary keywords (KEYWORDS.md)
    # stand in (VP-14): the indexer does the same, and a note without keywords misses every scoped query.
    derived_keywords = []
    if not keywords:
        from .frontmatter import declared_keywords, keywords_from_tags
        keywords = derived_keywords = keywords_from_tags(tags, declared_keywords(cfg["vault"]))
    if not keywords:
        # R-VAULT-016.C7 (#41): a note without keywords is invisible to every --keyword-scoped query, the
        # default way to query; it was a warning, and such notes piled up in the inbox (VP-27).
        raise CaptureError("No keywords: pass --keywords K[,K] (picking from KEYWORDS.md, `vg terms keywords`), "
                           "or a --tags value KEYWORDS.md declares. A note without keywords is invisible to every "
                           "--keyword-scoped query. Nothing was written.")

    abs_path = os.path.join(cfg["vault"], rel_path)
    if os.path.exists(abs_path) and not truthy(_g(inp, "overwrite")):
        return {"status": "exists", "path": rel_path,
                "message": "Note already exists. Use --overwrite to replace, or /vault-link to add links to it."}

    fm: dict = {"title": inp["title"], "type": type_, "tags": tags, "keywords": keywords}
    if projects:
        fm["projects"] = projects
    fm["status"] = inp["status"] if _g(inp, "status") in STATUSES else "active"
    fm["confidence"] = coalesce(_g(inp, "confidence"), DEFAULT_CONFIDENCE)
    if truthy(_g(inp, "source")):
        fm["source"] = inp["source"]
    if origin:
        fm["origin"] = origin
    fm["created"] = coalesce(_g(inp, "created"), today())
    fm["updated"] = today()
    if truthy(_g(inp, "session")):
        fm["session"] = inp["session"]
    sup = _g(inp, "supersedes")
    if isinstance(sup, list) and sup:
        fm["supersedes"] = sup
    elif isinstance(sup, str) and len(sup) > 0:
        fm["supersedes"] = sup

    body_in = _g(inp, "body")
    body = trim(js_str(body_in)) if body_in is not None else ""
    if not body:
        body = _template_for(type_, inp)
    contents = f"{serialize_frontmatter(fm, links)}\n\n# {js_str(inp['title'])}\n\n{body}\n{_related_section(links)}"
    from .vectors import write_check
    sup_targets = [s for s in (sup if isinstance(sup, list) else [sup] if sup else []) if s]
    replaced = _resolved_targets(cfg, sup_targets)
    # A correction restates the note it replaces, so that note is no near-copy to refuse against.
    check = write_check(cfg, contents, exclude=[rel_path, *replaced], allow_similar=truthy(_g(inp, "allowSimilar")))
    if "refuse" in check:
        raise CaptureError(check["refuse"])
    _write_file(cfg, rel_path, contents)

    backlinked = [] if _g(inp, "backlink") is False else _add_backlinks(cfg, rel_path, links, inp["title"])
    retired = {"superseded": [], "skipped": []}
    if sup_targets:
        from .staleness import mark_superseded
        retired = mark_superseded(cfg, sup_targets, rel_path)
    index_result = _reindex(cfg, [rel_path, *backlinked, *retired["superseded"]])
    result = {"status": "created", "path": rel_path, "type": type_, "links": len(links),
              "backlinked": backlinked, "indexed": index_result["indexed"]}
    if sup_targets:
        result["superseded"] = retired["superseded"]
        if retired["skipped"]:
            result["supersedeSkipped"] = retired["skipped"]
    if check.get("similar"):
        # Close but not a copy: candidates to link (or to supersede) rather than a second answer.
        result["similar"] = check["similar"]
        if check.get("nearCopy"):
            result["nearCopy"] = check["nearCopy"]
    elif "similarity" in check:
        result["similarity"] = check["similarity"]
    if inferred.get("project"):
        # R-VAULT-016.C8 (#41): the project and where it came from — the link targets or the working directory.
        via = (f"the notes it links to ({inferred['carriedBy']} of {inferred['of']})" if inferred["source"] == "links"
               else f"the working directory {inferred['from']}")
        result["projectInferred"] = {
            "project": inferred["project"], "source": inferred["source"],
            "hint": f"projects: [{inferred['project']}] from {via}; pass --project <id> to correct it, or "
                    "--project none if this note is not project work."}
    if origin:
        result["origin"] = (f"Captured outside any registered project: tagged #{origin} (the working folder) so a "
                            f"search for it finds this note. If {origin} is a project, add it to {inventory_path(cfg)}.")
    if inferred.get("inProject") and type_ in ("troubleshooting", "derived", "decision", "memory"):
        result["projectWarning"] = (f"Captured from {inferred['inProject']}, which matches no project in "
                                    f"{inventory_path(cfg)}: pass --project <id> (or add the repo as an alias "
                                    "there) so --project scopes can reach this note.")
    unknown_projects = unregistered_projects(cfg, projects)
    if unknown_projects:
        result["projectWarning"] = (f"Project id(s) {', '.join(unknown_projects)} are not in the project inventory "
                                    f"({inventory_path(cfg)}): add them there, or correct --project.")
    if derived_keywords:
        result["keywordsDerived"] = (f"keywords: {derived_keywords} from the note's tags (no --keywords given); "
                                     "correct with `vg meta <note> --add-keywords/--remove-keywords`.")
    return result


def _projects_for(cfg, value, link_targets=()):
    """(--project ids, inference). Explicit ids win; `--project none` means none and no inference;
    otherwise the project most link targets carry (R-VAULT-016.C8), else the working directory's (VP-7)."""
    from .projects import NONE, infer_from_cwd
    ids = normalise_projects(value)
    if ids == [NONE]:
        return [], {"none": True}
    if ids:
        return ids, {}
    from_links = _project_from_links(cfg, link_targets)
    if from_links:
        return [from_links["project"]], from_links
    inferred = infer_from_cwd(cfg)
    if inferred.get("project"):
        inferred["source"] = "cwd"
    return ([inferred["project"]] if inferred.get("project") else []), inferred


def _project_from_links(cfg, targets) -> dict | None:
    """The one project carried by more than half of the link targets (#41: a capture from one repository about
    another project's notes was filed under the repository's project). None when no project has a majority,
    or when two have the same count."""
    targets = [t for t in (targets or []) if t]
    if not targets:
        return None
    paths = _resolved_targets(cfg, targets)
    if not paths:
        return None
    try:
        db = open_db(cfg["db"], readonly=True, create=False)
    except Exception:
        return None
    counts: dict[str, int] = {}
    try:
        for p in dict.fromkeys(paths):
            row = db.get("SELECT projects FROM nodes WHERE path = ?", p)
            try:
                ids = json.loads(row["projects"]) if row and row["projects"] else []
            except (TypeError, ValueError):
                ids = []
            for pid in dict.fromkeys(ids):
                counts[pid] = counts.get(pid, 0) + 1
    except Exception:  # an index from before the projects column
        return None
    finally:
        db.close()
    n = len(targets)
    ranked = sorted(counts.items(), key=lambda kv: -kv[1])
    if not ranked or ranked[0][1] * 2 <= n or (len(ranked) > 1 and ranked[1][1] == ranked[0][1]):
        return None
    return {"project": ranked[0][0], "source": "links", "carriedBy": ranked[0][1], "of": n}


def _refuse_project_keywords(cfg, keywords) -> None:
    """R-VAULT-016.C7 (#41): `--keywords hackcad` where hackcad is an inventory project id is refused, naming
    `--project hackcad`: a project is ownership, a keyword a topic, and the two scopes do not mix (VP-33)."""
    if not keywords:
        return
    from .projects import load_inventory
    ids = {r["id"] for r in load_inventory(cfg)}
    hits = [k for k in keywords if k in ids]
    if hits:
        flags = " ".join(f"--project {h}" for h in hits)
        raise CaptureError(f"'{', '.join(hits)}' is a project id, not a keyword: use {flags} (and --keywords for "
                           "the topic, picking from KEYWORDS.md). Nothing was written.")


def _origin_folder(cfg, projects, inferred) -> str | None:
    """VP-17: work outside the project inventory (e.g. a QwenEvaluation folder) was captured with no project and
    no trace of where it came from, so a search for the folder's name found nothing. Such a capture is tagged
    with the slug of the repository folder (or the working folder, below home and outside the vault)."""
    if projects or inferred.get("none") or inferred.get("project"):
        return None
    from .projects import slug
    folder = inferred.get("inProject")
    if not folder:
        cwd = os.path.abspath(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
        home, vault = os.path.expanduser("~"), os.path.abspath(cfg.get("vault") or "/nonexistent")
        if cwd == home or not cwd.startswith(home + os.sep) or cwd == vault or cwd.startswith(vault + os.sep):
            return None
        folder = cwd
    return slug(os.path.basename(folder.rstrip(os.sep))) or None


def _normalize_type(t) -> str:
    s = js_str(coalesce(t, "derived")).lower()
    return s if s in NOTE_TYPES else "derived"


def _normalize_keywords(keywords) -> list[str]:
    out = {trim(js_str(k)).lower() for k in (keywords or [])}
    return sorted((k for k in out if k), key=utf16_key)


def _normalize_tags(tags, type_, projects) -> list[str]:
    out = {re.sub(r"\A#", "", js_str(t)).lower() for t in (tags or [])}
    out.discard("")
    out.add(type_)
    out.update(projects or [])
    if type_ in MEMORY_TYPES:
        out.add("ai-note")
    return sorted(out, key=utf16_key)


def _normalize_links(links) -> list[dict]:
    out = []
    for link in links or []:
        is_str = isinstance(link, str)
        target_value = link if is_str else (link.get("target", UNDEF) if isinstance(link, dict) else UNDEF)
        target = strip_wikilink(target_value)
        if not target:
            continue
        raw_rel = None if is_str else (link.get("rel") if isinstance(link, dict) else None)
        rel, _, _ = normalize_rel(raw_rel)
        weight_in = None if is_str else (link.get("weight") if isinstance(link, dict) else None)
        note = None if is_str else (link.get("note") if isinstance(link, dict) else None)
        weight = clamp_weight(rel_weight(rel) if weight_in is None else weight_in)
        _check_relates_to(target, raw_rel, rel, weight)
        out.append({
            "target": target,
            "rel": rel,
            "weight": weight,
            "note": "" if note is None else note,
        })
    return out


def _check_relates_to(target, raw_rel, rel, weight):
    """A strong link must say what kind of link it is. `relates-to` above the read-time cap
    would be capped anyway (query_graph.py), so writing it only hides the missing relation."""
    if rel != "relates-to" or weight <= RELATES_TO_MAX_WEIGHT:
        return
    said = f"'{js_str(raw_rel)}' is not in the vocabulary and became relates-to" \
        if truthy(raw_rel) and js_str(raw_rel).strip().lower() != "relates-to" else "relates-to"
    raise CaptureError(
        f"link to {target}: {said} at weight {weight}. relates-to may not exceed "
        f"{RELATES_TO_MAX_WEIGHT} — name the relation (explains, depends-on, caused-by, fixes, "
        f"implements, constrains, alternative-to, ... see `vg vocab`) or lower the weight.")


def _related_section(links) -> str:
    if not links:
        return ""
    lines = [f"- `{l['rel']}` → [[{l['target']}]]" + (f" — {js_str(l['note'])}" if truthy(l["note"]) else "")
             for l in links]
    return "\n## Related\n\n" + "\n".join(lines) + "\n"


def _add_backlinks(cfg, new_rel_path, links, new_title) -> list[str]:
    """Write the inverse link into each target's frontmatter (only at weight >= 0.5)."""
    db = open_db(cfg["db"], readonly=True, create=False)
    touched = []
    try:
        for link in links:
            if link["weight"] < 0.5:
                continue
            target_path = resolve_path(db, link["target"])
            if not target_path or is_read_only_path(target_path, cfg):
                continue
            if not os.path.exists(os.path.join(cfg["vault"], target_path)):
                continue
            back_slug = re.sub(r"\.md\Z", "", new_rel_path.split("/")[-1])
            result = add_link_to_file(cfg, target_path, {
                "target": back_slug, "rel": inverse_rel(link["rel"]),
                "weight": link["weight"], "note": f"see {js_str(new_title)}",
            })
            if result.get("changed"):
                touched.append(target_path)
    finally:
        db.close()
    return touched


# ── link curation ────────────────────────────────────────────────────────────


def add_link_to_file(cfg, rel_path, link, replace=False) -> dict:
    """Add or update a semantic link in a note's frontmatter. Idempotent. With `replace`,
    every existing link to the same target is removed first, so a relation can change."""
    _assert_writable(rel_path, cfg)
    abs_path = os.path.join(cfg["vault"], rel_path)
    if not os.path.exists(abs_path):
        return {"changed": False, "error": f"Note not found: {rel_path}"}
    with open(abs_path, "rb") as fh:
        raw = fh.read().decode("utf-8", errors="replace")
    parsed = parse_note(raw)
    target = strip_wikilink(link["target"])
    rel, _, _ = normalize_rel(link.get("rel"))
    weight = clamp_weight(rel_weight(rel) if link.get("weight") is None else link["weight"])

    links = list(parsed["links"])
    others = sorted({l["rel"] for l in links if strip_wikilink(l["target"]).lower() == target.lower() and l["rel"] != rel})
    replaced = []
    if replace and others:
        replaced = [l for l in links if strip_wikilink(l["target"]).lower() == target.lower() and l["rel"] != rel]
        links = [l for l in links if l not in replaced]
    existing = next((l for l in links if strip_wikilink(l["target"]).lower() == target.lower() and l["rel"] == rel), None)
    note_in = link.get("note")
    if existing is not None:
        if not replaced and existing["weight"] == weight and coalesce(existing.get("note"), "") == coalesce(note_in, ""):
            return {"changed": False, "path": rel_path, "target": target, "rel": rel, "weight": weight,
                    "reason": "link already present"}
        existing["weight"] = weight
        if truthy(note_in):
            existing["note"] = note_in
    else:
        links.append({"target": target, "rel": rel, "weight": weight, "note": coalesce(note_in, "")})

    fields = {**parsed["frontmatter"], "updated": today()}
    fields.pop("links", None)
    _write_file(cfg, rel_path, replace_frontmatter(raw, serialize_frontmatter(fields, links)))
    out = {"changed": True, "path": rel_path, "target": target, "rel": rel, "weight": weight}
    if replaced:
        out["replaced"] = [{"rel": l["rel"], "weight": l["weight"]} for l in replaced]
    elif others:
        out["existing_rels"] = others
    return out


def _note_for_write(cfg, rel_path_input):
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        rel_path = _existing_path(db, rel_path_input)
        title = None
        if rel_path:
            row = db.get("SELECT title FROM nodes WHERE path = ?", rel_path)
            title = row["title"] if row and row.get("title") else rel_path
    finally:
        db.close()
    if not rel_path or not os.path.isfile(os.path.join(cfg["vault"], rel_path)):
        raise CaptureError(f"Note not found: {js_str(rel_path_input)}")
    _assert_writable(rel_path, cfg)
    return rel_path, title


def link_notes(cfg, rel_path_input, links, replace=False, backlink=True, allow_dangling=False) -> dict:
    """Add, strengthen or (with `replace`) re-type links. Strong links are reciprocated
    exactly as capture does (R-VAULT-016, R-VAULT-039)."""
    rel_path, title = _note_for_write(cfg, rel_path_input)
    normalized = _normalize_links(links)
    if not normalized:
        raise CaptureError("link needs at least one target:rel:weight spec")
    check_link_targets(cfg, normalized, allow_dangling)
    results = [add_link_to_file(cfg, rel_path, l, replace=replace) for l in normalized]
    changed = any(r.get("changed") for r in results)
    backlinked = []
    if backlink:
        strong = [l for l, r in zip(normalized, results) if r.get("changed") and r.get("weight", 0) >= 0.5]
        backlinked = _add_backlinks(cfg, rel_path, strong, title)
    if changed or backlinked:
        _reindex(cfg, [rel_path, *backlinked])
    return {"path": rel_path, "results": results, "backlinked": backlinked, "reindexed": bool(changed or backlinked)}


def unlink_note(cfg, rel_path_input, specs) -> dict:
    """Remove a note's links to each target, or only those of one relation (R-VAULT-039).
    The target's reciprocal is left in place (R-VAULT-034) and named in the result."""
    rel_path, _ = _note_for_write(cfg, rel_path_input)
    wanted = []
    for spec in specs or []:
        target, _, rel = js_str(spec).partition(":")
        target = strip_wikilink(target)
        if target:
            wanted.append((target.lower(), normalize_rel(rel)[0] if rel else None))
    if not wanted:
        raise CaptureError("unlink needs at least one target or target:rel")
    abs_path = os.path.join(cfg["vault"], rel_path)
    with open(abs_path, "rb") as fh:
        raw = fh.read().decode("utf-8", errors="replace")
    parsed = parse_note(raw)

    def matches(l):
        t = strip_wikilink(l["target"]).lower()
        return any(t == wt and (wr is None or l["rel"] == wr) for wt, wr in wanted)
    removed = [l for l in parsed["links"] if matches(l)]
    result = {"path": rel_path, "changed": bool(removed),
              "removed": [{"target": strip_wikilink(l["target"]), "rel": l["rel"], "weight": l["weight"]} for l in removed],
              "reciprocals_kept": [], "reindexed": False}
    if not removed:
        return result
    kept = [l for l in parsed["links"] if not matches(l)]
    fields = {**parsed["frontmatter"], "updated": today()}
    fields.pop("links", None)
    _write_file(cfg, rel_path, replace_frontmatter(raw, serialize_frontmatter(fields, kept)))
    self_slug = re.sub(r"\.md\Z", "", rel_path.split("/")[-1]).lower()
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        for l in removed:
            target_path = _existing_path(db, l["target"])
            if not target_path or target_path in result["reciprocals_kept"]:
                continue
            try:
                with open(os.path.join(cfg["vault"], target_path), "rb") as fh:
                    target_links = parse_note(fh.read().decode("utf-8", errors="replace"))["links"]
            except OSError:
                continue
            if any(strip_wikilink(tl["target"]).lower() in (self_slug, rel_path.lower()) for tl in target_links):
                result["reciprocals_kept"].append(target_path)
    finally:
        db.close()
    _reindex(cfg, [rel_path])
    result["reindexed"] = True
    return result


# ── memory / troubleshooting ─────────────────────────────────────────────────


def capture_memory(cfg, inp: dict) -> dict:
    decision = _g(inp, "decision")
    if not truthy(decision):
        raise CaptureError("memory capture requires a decision statement")
    decision = js_str(decision)
    title = coalesce(_g(inp, "title"), _utf16_prefix(decision, 80))
    parts = [
        f"**Decision:** {trim(decision)}",
        "",
        f"**Why:** {trim(js_str(coalesce(_g(inp, 'why'), 'Not recorded.')))}",
        "",
        f"**How to apply:** {trim(js_str(coalesce(_g(inp, 'howToApply'), 'Follow the decision above whenever this area is touched.')))}",
    ]
    if truthy(_g(inp, "alternatives")):
        parts += ["", f"**Alternatives rejected:** {trim(js_str(inp['alternatives']))}"]
    if truthy(_g(inp, "evidence")):
        parts += ["", f"**Evidence:** {trim(js_str(inp['evidence']))}"]
    return capture_note(cfg, {**inp, "title": title, "type": "memory", "body": "\n".join(parts),
                              "confidence": coalesce(_g(inp, "confidence"), "verified"),
                              "source": coalesce(_g(inp, "source"), "session decision")})


def capture_troubleshooting(cfg, inp: dict) -> dict:
    symptom = _g(inp, "symptom")
    if not truthy(symptom):
        raise CaptureError("troubleshooting capture requires a symptom")
    symptom = js_str(symptom)
    parts = [
        f"**Symptom:** {trim(symptom)}",
        "",
        f"**Root cause:** {trim(js_str(coalesce(_g(inp, 'rootCause'), 'Not yet identified.')))}",
        "",
        f"**Fix:** {trim(js_str(coalesce(_g(inp, 'fix'), 'Not yet resolved.')))}",
        "",
        f"**Prevention:** {trim(js_str(coalesce(_g(inp, 'prevention'), 'Check for this symptom before changing this area.')))}",
        f"\n**Tried and rejected:** {trim(js_str(inp['tried']))}" if truthy(_g(inp, "tried")) else "",
        f"\n**Environment:** {trim(js_str(inp['environment']))}" if truthy(_g(inp, "environment")) else "",
    ]
    body = "\n".join(p for p in parts if p)
    return capture_note(cfg, {**inp, "title": coalesce(_g(inp, "title"), _utf16_prefix(symptom, 80)),
                              "type": "troubleshooting", "body": body,
                              "confidence": coalesce(_g(inp, "confidence"), "verified"),
                              "source": coalesce(_g(inp, "source"), "troubleshooting session")})


def _utf16_prefix(s: str, n: int) -> str:
    units = s.encode("utf-16-le", "surrogatepass")
    return units[: 2 * n].decode("utf-16-le", "surrogatepass") if len(units) > 2 * n else s


# ── daily log ────────────────────────────────────────────────────────────────


def append_daily_log(cfg, entry, opts=None) -> dict:
    opts = opts or {}
    if entry is None or entry is UNDEF or not trim(js_str(entry)):
        raise CaptureError("daily log requires entry text")
    entry = js_str(entry)
    date = coalesce(_g(opts, "date"), today())
    rel_path = os.path.join(cfg["dailyDir"], f"{js_str(date)}.md")
    _assert_writable(rel_path, cfg)
    abs_path = os.path.join(cfg["vault"], rel_path)

    section = coalesce(_g(opts, "section"), "Work Log")
    time = coalesce(_g(opts, "time"), local_time_hhmm())
    tags = " ".join("#" + re.sub(r"\A#", "", js_str(t)) for t in (_g(opts, "tags") or []))
    links = " ".join(f"[[{strip_wikilink(l)}]]" for l in (_g(opts, "links") or []))
    line = f"- **{js_str(time)}** {trim(entry)}" + (f" {links}" if links else "") + (f" {tags}" if tags else "")

    if os.path.exists(abs_path):
        with open(abs_path, "rb") as fh:
            contents = fh.read().decode("utf-8", errors="replace")
        contents = _append_under_heading(contents, js_str(section), line)
    else:
        fm = serialize_frontmatter({"title": date, "type": "daily", "tags": ["daily", "worklog"],
                                    "status": "active", "confidence": "verified",
                                    "created": date, "updated": date}, [])
        contents = f"{fm}\n\n# {js_str(date)}\n\n## {js_str(section)}\n\n{line}\n"
    _write_file(cfg, rel_path, contents)
    _reindex(cfg, [rel_path])
    return {"status": "logged", "path": rel_path, "section": section, "entry": line}


def _append_under_heading(contents: str, heading: str, line: str) -> str:
    lines = re.split(r"\r?\n", contents)
    needle = heading.lower()
    start, level = -1, 2
    head_re = re.compile(r"\A(#{1,6})[ \t]+([^\n\r  ]+?)[ \t]*\Z")
    for i, l in enumerate(lines):
        m = head_re.match(l)
        if m and m.group(2).lower() == needle:
            start, level = i, len(m.group(1))
            break
    if start == -1:
        return f"{trim_end(contents)}\n\n## {heading}\n\n{line}\n"
    end = len(lines)
    for i in range(start + 1, len(lines)):
        m = re.match(r"\A(#{1,6})[ \t]+", lines[i])
        if m and len(m.group(1)) <= level:
            end = i
            break
    while end > start + 1:
        prev = trim(lines[end - 1])
        if prev == "" or re.fullmatch(r"-{3,}|\*{3,}|_{3,}", prev):
            end -= 1
            continue
        break
    if end - 1 >= 0 and trim(lines[end - 1]) == "-":
        lines[end - 1:end] = [line]
    else:
        lines.insert(end, line)
    return "\n".join(lines)


# ── templates ────────────────────────────────────────────────────────────────


def _template_for(type_, inp) -> str:
    def g(k, default):
        return js_str(coalesce(_g(inp, k), default))
    if type_ == "decision":
        return "\n".join([f"**Decision:** {g('decision', '<what was decided>')}", "",
                          f"**Why:** {g('why', '<the constraint or evidence that drove it>')}", "",
                          f"**How to apply:** {g('howToApply', '<what a future session should do>')}"])
    if type_ == "toolchain":
        return "\n".join([f"**Tool:** {g('tool', '<tool, runtime, or CLI>')}", "",
                          f"**Behaviour:** {g('behaviour', '<what it actually does>')}", "",
                          f"**Rule:** {g('rule', '<the reusable rule to follow next time>')}"])
    if type_ == "concept":
        return "\n".join([f"**Definition:** {g('definition', '<one-sentence definition>')}", "",
                          "**Details:**", "", g("details", "<what a developer needs to know>")])
    return "\n".join([f"**Fact:** {g('fact', '<the fact established>')}", "",
                      f"**How it was established:** {g('method', '<derivation, experiment, or source>')}", "",
                      f"**Applies when:** {g('applies', '<the situation this is relevant to>')}"])
