"""Curation writes that keep notes and the index consistent: move, delete, merge, the inbox,
supersession pairs and the global keyword/tag lists (Vault Analysis curation screen).

Every write here is a dry run unless `apply` is set, and the dry run lists exactly what the
apply would change. Notes in read-only areas are never written: a move or delete of one is
refused, and a read-only note that links to a moved or removed note is reported, not edited.

Links in this vault resolve by file name (`target: some-note`, `[[some-note]]`) unless the
target spells a path (`Areas/AI/some-note`). So:
- a **move** that keeps the file name only rewrites path-spelled references; a rename rewrites
  every reference;
- a **delete** removes the links that point at the note (front matter) and turns body wikilinks
  into plain text, then moves the file to `<vault>/.trash/<stamp>/`, which the indexer ignores;
- **relink** points path-spelled dangling links at the one note that now has that file name;
- a **merge** writes the merged text into the note that is kept, points every reference to the
  absorbed note at the kept one, and trashes the absorbed note.
The index is updated in place (rows renamed or removed, chunk vectors carried over on a move)
and the touched notes are reindexed before the command returns.
"""
from __future__ import annotations

import os
import re
import shutil
from datetime import datetime

from ..config import is_read_only_path
from .capture import CaptureError, _assert_writable, _existing_path, _reindex, today
from .db import open_db
from .edit import _stamp_updated, content_hash, read_file_text
from .frontmatter import FM_RE, extract_keywords, parse_note, quote_if_needed, strip_wikilink
from .meta import _clean_keywords, _clean_tags, _current_tags, _set_field
from .query import resolve_path

TRASH_DIR = ".trash"
_PER_PATH_TABLES = ("node_fts", "tags", "keywords", "projects", "issues")


# ── names and references ─────────────────────────────────────────────────────


def _stem(path: str) -> str:
    return re.sub(r"\.md\Z", "", path.split("/")[-1])


def _names(path: str) -> set[str]:
    """Every spelling a link can use for the note at `path` (lower-cased, without `.md`)."""
    no_ext = re.sub(r"\.md\Z", "", path)
    return {no_ext.lower(), _stem(path).lower()}


def _ref_key(raw: str) -> str:
    t = strip_wikilink(raw).strip().strip("\"'")
    t = t.split("#", 1)[0].split("|", 1)[0].strip()
    return re.sub(r"\.md\Z", "", t).lower()


def _replacement(raw_target: str, new_path: str | None) -> str:
    """The new spelling for a reference: a path for a path-spelled one, else the file name."""
    if new_path is None:
        return ""
    t = strip_wikilink(raw_target).strip().strip("\"'")
    no_ext = re.sub(r"\.md\Z", "", new_path)
    return no_ext if "/" in t else _stem(new_path)


_FM_TARGET = re.compile(r"(?m)^([ \t]*-?[ \t]*target:[ \t]*)(\S.*?)[ \t]*$")
_FM_SUPERSEDES = re.compile(r"(?m)^((?:supersedes|superseded-by):[ \t]*)(\S.*?)[ \t]*$")
_FM_LIST_ITEM = re.compile(r"(?m)^([ \t]+-[ \t]+)(\S.*?)[ \t]*$")
_WIKILINK = re.compile(r"(!?)\[\[([^\]|#\n]+)((?:#[^\]|\n]*)?)((?:\|[^\]\n]*)?)\]\]")


def _drop_links_to(text: str, names: set[str]) -> tuple[str, int]:
    """Remove each front-matter link whose target is one of `names`, rewriting the front matter the
    way `vg link` does."""
    parsed = parse_note(text)
    kept = [l for l in parsed["links"] if _ref_key(l["target"]) not in names]
    removed = len(parsed["links"]) - len(kept)
    if not removed:
        return text, 0
    from .frontmatter import replace_frontmatter, serialize_frontmatter
    fields = dict(parsed["frontmatter"])
    fields.pop("links", None)
    return replace_frontmatter(text, serialize_frontmatter(fields, kept)), removed


def retarget_text(text: str, old_path: str, new_path: str | None, self_path: str | None = None) -> tuple[str, int]:
    """Rewrite references to `old_path` in one note's text: to `new_path`, or (None) remove them —
    front-matter links are dropped and body wikilinks become their plain text. A reference that
    would point a note at itself (`self_path` == new_path) is dropped as well.
    Returns (text, references changed)."""
    names = _names(old_path)
    count = 0
    drop = new_path is None or (self_path is not None and new_path == self_path)
    if drop and FM_RE.match(text):
        text, count = _drop_links_to(text, names)
    m = FM_RE.match(text)
    if m:
        fm = m.group(1)
        if not drop:
            def sub_target(mm):
                nonlocal count
                rep = _replacement(mm.group(2), new_path)
                if _ref_key(mm.group(2)) not in names or _ref_key(mm.group(2)) == rep.lower():
                    return mm.group(0)
                count += 1
                return mm.group(1) + quote_if_needed(rep)
            fm = _FM_TARGET.sub(sub_target, fm)

        def sub_scalar(mm):
            nonlocal count
            val = mm.group(2)
            if val.startswith("["):
                items = [s.strip() for s in val.strip("[]").split(",") if s.strip()]
                hit = [s for s in items if _ref_key(s) in names
                       and (drop or _ref_key(s) != _replacement(s, new_path).lower())]
                if not hit:
                    return mm.group(0)
                count += len(hit)
                keep = [s if _ref_key(s) not in names else ("" if drop else _replacement(s, new_path)) for s in items]
                keep = [s for s in keep if s]
                return mm.group(1) + "[" + ", ".join(keep) + "]" if keep else mm.group(1) + "[]"
            if _ref_key(val) not in names or (not drop and _ref_key(val) == _replacement(val, new_path).lower()):
                return mm.group(0)
            count += 1
            return mm.group(1) + ("[]" if drop else quote_if_needed(_replacement(val, new_path)))
        fm = _FM_SUPERSEDES.sub(sub_scalar, fm)
        # Block-list form of `supersedes:` items.
        def sub_block(block):
            nonlocal count
            head, body = block.group(1), block.group(2)
            def item(mm):
                nonlocal count
                if _ref_key(mm.group(2)) not in names or (
                        not drop and _ref_key(mm.group(2)) == _replacement(mm.group(2), new_path).lower()):
                    return mm.group(0)
                count += 1
                return "" if drop else mm.group(1) + quote_if_needed(_replacement(mm.group(2), new_path))
            new_body = _FM_LIST_ITEM.sub(item, body)
            new_body = re.sub(r"\n{2,}", "\n", new_body)
            return head + new_body
        fm = re.sub(r"(?m)^((?:supersedes|superseded-by):[ \t]*\n)((?:[ \t]+-[^\n]*(?:\n|\Z))+)", sub_block, fm)
        text = text[:m.start(1)] + fm + text[m.end(1):]
        body_start = m.start(1) + len(fm)
    else:
        body_start = 0

    def sub_wiki(mm):
        nonlocal count
        if _ref_key(mm.group(2)) not in names or (
                not drop and _ref_key(mm.group(2)) == _replacement(mm.group(2), new_path).lower()):
            return mm.group(0)
        count += 1
        if drop:
            alias = mm.group(4)[1:] if mm.group(4) else ""
            return alias or mm.group(2).split("/")[-1]
        return f"{mm.group(1)}[[{_replacement(mm.group(2), new_path)}{mm.group(3)}{mm.group(4)}]]"
    body = _WIKILINK.sub(sub_wiki, text[body_start:])
    return text[:body_start] + body, count


def _dedupe_links(text: str) -> str:
    """After a merge two links can name the same target and relation: keep the strongest."""
    parsed = parse_note(text)
    links = parsed["links"]
    seen: dict = {}
    for l in links:
        key = (_ref_key(l["target"]), l["rel"])
        if key not in seen or (l["weight"] or 0) > (seen[key]["weight"] or 0):
            seen[key] = l
    if len(seen) == len(links):
        return text
    from .frontmatter import replace_frontmatter, serialize_frontmatter
    fields = dict(parsed["frontmatter"])
    fields.pop("links", None)
    return replace_frontmatter(text, serialize_frontmatter(fields, list(seen.values())))


def _referrers(db, path: str) -> list[str]:
    """Notes whose text may reference `path`: indexed edges into it, plus a `supersedes:` field."""
    rows = {r["src_path"] for r in db.all("SELECT DISTINCT src_path FROM edges WHERE dst_path = ?", path)}
    return sorted(rows - {path})


# ── index bookkeeping ────────────────────────────────────────────────────────


def _forget(db, path: str, keep_vectors_as: str | None = None) -> None:
    """Remove a note's rows; with `keep_vectors_as`, its chunk vectors move to the new path."""
    for table in _PER_PATH_TABLES:
        db.run(f"DELETE FROM {table} WHERE path = ?", path)
    db.run("DELETE FROM edges WHERE src_path = ?", path)
    if keep_vectors_as:
        db.run("DELETE FROM chunks WHERE path = ?", keep_vectors_as)
        db.run("DELETE FROM note_vectors WHERE path = ?", keep_vectors_as)
        db.run("UPDATE chunks SET path = ? WHERE path = ?", keep_vectors_as, path)
        db.run("UPDATE note_vectors SET path = ? WHERE path = ?", keep_vectors_as, path)
    else:
        db.run("DELETE FROM chunks WHERE path = ?", path)
        db.run("DELETE FROM note_vectors WHERE path = ?", path)
    db.run("DELETE FROM nodes WHERE path = ?", path)


def _mark_stale(db, paths) -> None:
    """Make the next reindex of these notes rebuild their rows even though their text is unchanged:
    their links may resolve differently now that a note moved or went away."""
    for p in paths:
        db.run("UPDATE nodes SET content_hash = '', updated_at = '' WHERE path = ?", p)


def _write(cfg, rel_path: str, text: str) -> None:
    _assert_writable(rel_path, cfg)
    with open(os.path.join(cfg["vault"], rel_path), "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def _trash(cfg, rel_path: str) -> str:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = os.path.join(TRASH_DIR, stamp, rel_path)
    abs_dest = os.path.join(cfg["vault"], dest)
    os.makedirs(os.path.dirname(abs_dest), exist_ok=True)
    shutil.move(os.path.join(cfg["vault"], rel_path), abs_dest)
    return dest


def _resolve(cfg, note) -> str:
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        path = _existing_path(db, note) or (resolve_path(db, note) if note else "")
        found = bool(path) and db.get("SELECT path FROM nodes WHERE path = ?", path) is not None
    finally:
        db.close()
    if not found or not os.path.isfile(os.path.join(cfg["vault"], path)):
        raise CaptureError(f"Note not found: {note}")
    return path


def _rewrite_referrers(cfg, referrers, old, new, self_path=None):
    """Apply retarget_text to each referrer. Returns (changed paths, read-only paths left as they are)."""
    changed, read_only = [], []
    for ref in referrers:
        if is_read_only_path(ref, cfg):
            read_only.append(ref)
            continue
        abs_ref = os.path.join(cfg["vault"], ref)
        if not os.path.isfile(abs_ref):
            continue
        raw = read_file_text(abs_ref)
        text, n = retarget_text(raw, old, new, self_path=ref if self_path is None else self_path)
        if n:
            _write(cfg, ref, _stamp_updated(_dedupe_links(text) if new else text))
            changed.append(ref)
    return changed, read_only


def _plan_referrers(cfg, referrers, old, new):
    plan = []
    for ref in referrers:
        entry = {"path": ref}
        if is_read_only_path(ref, cfg):
            entry["read_only"] = True
        else:
            try:
                _, n = retarget_text(read_file_text(os.path.join(cfg["vault"], ref)), old, new, self_path=ref)
            except OSError:
                n = 0
            entry["references"] = n
        plan.append(entry)
    return plan


# ── move ─────────────────────────────────────────────────────────────────────


def move_note(cfg, note, folder, name=None, apply=False) -> dict:
    src = _resolve(cfg, note)
    if is_read_only_path(src, cfg):
        raise CaptureError(f"{src} is in a read-only area and cannot be moved.")
    folder = (folder or "").strip().strip("/")
    if folder.startswith(TRASH_DIR) or ".." in folder.split("/"):
        raise CaptureError(f"Not a vault folder: {folder}")
    filename = (re.sub(r"\.md\Z", "", name.strip()) + ".md") if name else src.split("/")[-1]
    if "/" in filename:
        raise CaptureError("--name is a file name, not a path; give the folder separately.")
    dest = f"{folder}/{filename}" if folder else filename
    if dest == src:
        return {"apply": apply, "from": src, "to": dest, "changed": False, "reason": "already there"}
    if is_read_only_path(dest, cfg):
        raise CaptureError(f"{folder} is a read-only area; nothing is moved into it.")
    if os.path.exists(os.path.join(cfg["vault"], dest)):
        raise CaptureError(f"{dest} already exists.")
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        clash = db.get("SELECT path FROM nodes WHERE path LIKE ? AND path <> ?", f"%/{filename}", src) \
            or db.get("SELECT path FROM nodes WHERE path = ? AND path <> ?", filename, src)
        referrers = _referrers(db, src)
    finally:
        db.close()
    renamed = _stem(dest) != _stem(src)
    if renamed and clash:
        raise CaptureError(f"Another note is already named {filename} ({clash['path']}); links by name would "
                           "become ambiguous. Pick another --name.")
    out = {"apply": apply, "from": src, "to": dest, "renamed": renamed,
           "referrers": _plan_referrers(cfg, referrers, src, dest)}
    out["to_rewrite"] = sum(1 for r in out["referrers"] if r.get("references"))
    out["read_only_referrers"] = [r["path"] for r in out["referrers"] if r.get("read_only")]
    if not apply:
        return out
    os.makedirs(os.path.dirname(os.path.join(cfg["vault"], dest)) or cfg["vault"], exist_ok=True)
    os.rename(os.path.join(cfg["vault"], src), os.path.join(cfg["vault"], dest))
    changed, _ = _rewrite_referrers(cfg, referrers, src, dest)
    db = open_db(cfg["db"])
    try:
        with db.transaction():
            _forget(db, src, keep_vectors_as=dest)
            _mark_stale(db, referrers)
    finally:
        db.close()
    out["rewritten"] = changed
    out["indexed"] = _reindex(cfg, [dest, *referrers])["indexed"]
    out["changed"] = True
    return out


# ── delete ───────────────────────────────────────────────────────────────────


def delete_note(cfg, note, apply=False, keep_links=False) -> dict:
    path = _resolve(cfg, note)
    if is_read_only_path(path, cfg):
        raise CaptureError(f"{path} is in a read-only area and cannot be deleted.")
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        referrers = _referrers(db, path)
        title = (db.get("SELECT title FROM nodes WHERE path = ?", path) or {}).get("title")
    finally:
        db.close()
    out = {"apply": apply, "path": path, "title": title, "keep_links": keep_links,
           "referrers": _plan_referrers(cfg, referrers, path, None)}
    out["read_only_referrers"] = [r["path"] for r in out["referrers"] if r.get("read_only")]
    if not apply:
        return out
    changed = [] if keep_links else _rewrite_referrers(cfg, referrers, path, None)[0]
    out["trashed_to"] = _trash(cfg, path)
    db = open_db(cfg["db"])
    try:
        with db.transaction():
            _forget(db, path)
            _mark_stale(db, referrers)
    finally:
        db.close()
    out["unlinked"] = changed
    out["indexed"] = _reindex(cfg, referrers)["indexed"] if referrers else 0
    out["deleted"] = True
    return out


# ── relink ───────────────────────────────────────────────────────────────────


def relink(cfg, apply=False) -> dict:
    """Repair dangling links that spell a path which no longer exists (a folder was renamed or a note
    moved outside `sio-vault move`): when exactly one note has that file name, the reference is
    rewritten to its current path. Links that name only a file name, and paths whose file name
    matches no note or several, are listed for a person to decide. Read-only notes are reported,
    never written."""
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        rows = db.all("""SELECT DISTINCT e.src_path, e.dst_path FROM edges e
                         LEFT JOIN nodes n ON n.path = e.dst_path WHERE n.path IS NULL
                         ORDER BY e.src_path, e.dst_path""")
        by_stem: dict[str, list[str]] = {}
        for r in db.all("SELECT path FROM nodes"):
            by_stem.setdefault(_stem(r["path"]).lower(), []).append(r["path"])
    finally:
        db.close()
    fixes: dict[str, list[tuple[str, str]]] = {}
    unresolved = []
    name_only = 0
    for r in rows:
        src, dst = r["src_path"], r["dst_path"]
        if "/" not in dst:
            name_only += 1
            continue
        found = by_stem.get(_stem(dst).lower(), [])
        if len(found) == 1:
            fixes.setdefault(src, []).append((dst, found[0]))
        else:
            unresolved.append({"path": src, "target": dst,
                               "reason": "ambiguous" if found else "no note with that name",
                               "candidates": sorted(found)})
    notes, read_only = [], []
    for src, pairs in sorted(fixes.items()):
        entry = {"path": src, "links": [{"from": old, "to": new} for old, new in pairs]}
        if is_read_only_path(src, cfg):
            read_only.append(entry)
            continue
        abs_src = os.path.join(cfg["vault"], src)
        if not os.path.isfile(abs_src):
            continue
        raw = read_file_text(abs_src)
        text, n = raw, 0
        for old, new in pairs:
            text, k = retarget_text(text, old, new, self_path=src)
            n += k
        if not n:
            entry["reason"] = "the stored target is not spelled this way in the text (relative link?)"
            unresolved.append({"path": src, "target": ", ".join(o for o, _ in pairs),
                               "reason": entry["reason"], "candidates": []})
            continue
        entry["references"] = n
        notes.append((entry, text))
    out = {"apply": apply,
           "notes": [e for e, _ in notes],
           "to_rewrite": len(notes),
           "references": sum(e["references"] for e, _ in notes),
           "read_only": read_only,
           "unresolved": unresolved,
           "name_only_dangling": name_only}
    if not apply or not notes:
        return out
    changed = []
    for entry, text in notes:
        _write(cfg, entry["path"], _stamp_updated(_dedupe_links(text)))
        changed.append(entry["path"])
    db = open_db(cfg["db"])
    try:
        with db.transaction():
            _mark_stale(db, changed)
    finally:
        db.close()
    out["rewritten"] = changed
    out["indexed"] = _reindex(cfg, changed)["indexed"]
    return out


# ── merge ────────────────────────────────────────────────────────────────────


def _strip_h1(body: str) -> str:
    return re.sub(r"\A\s*#\s[^\n]*\n+", "", body)


def _list_field(fm: dict, key: str) -> list[str]:
    v = fm.get(key)
    return [str(x) for x in v] if isinstance(v, list) else ([str(v)] if v else [])


def merge_draft(keep_text: str, absorb_text: str, keep_path: str, absorb_path: str) -> str:
    """A mechanical starting point: the kept note's front matter with the absorbed note's keywords,
    tags, projects and links added (links between the two dropped), status active, and the absorbed
    note's body appended under a heading. The curator (or the agent) edits it before applying."""
    keep, absorb = parse_note(keep_text), parse_note(absorb_text)
    kfm, afm = keep["frontmatter"], absorb["frontmatter"]
    text = keep_text
    kw = extract_keywords(kfm)
    kw += [k for k in extract_keywords(afm) if k not in kw]
    tags = _current_tags(kfm)
    tags += [t for t in _current_tags(afm) if t not in tags]
    if FM_RE.match(text):
        text = _set_field(text, "keywords", _clean_keywords(kw))
        text = _set_field(text, "tags", _clean_tags(tags))
        projects = _list_field(kfm, "projects")
        projects += [p for p in _list_field(afm, "projects") if p not in projects]
        if projects:
            text = _set_field(text, "projects", projects)
        from .staleness import set_status_text
        text = set_status_text(text, "active")
    # Links the absorbed note had, except those to either note.
    pair = _names(keep_path) | _names(absorb_path)
    existing = {(_ref_key(l["target"]), l["rel"]) for l in keep["links"]}
    extra = [l for l in absorb["links"] if _ref_key(l["target"]) not in pair
             and (_ref_key(l["target"]), l["rel"]) not in existing]
    text, _ = retarget_text(text, absorb_path, None)   # the kept note's links to the absorbed one
    if extra:
        from .frontmatter import replace_frontmatter, serialize_frontmatter
        parsed = parse_note(text)
        fields = dict(parsed["frontmatter"])
        fields.pop("links", None)
        text = replace_frontmatter(text, serialize_frontmatter(fields, parsed["links"] + extra))
    a_title = afm.get("title") or _stem(absorb_path)
    addition = _strip_h1(absorb["body"]).strip()
    text = text.rstrip("\n") + f"\n\n## Merged from {a_title} ({today()})\n\n{addition}\n"
    return text


def merge_notes(cfg, keep, absorb, text=None, expect_keep=None, expect_absorb=None, apply=False) -> dict:
    keep_path, absorb_path = _resolve(cfg, keep), _resolve(cfg, absorb)
    if keep_path == absorb_path:
        raise CaptureError("A note cannot be merged into itself.")
    for p in (keep_path, absorb_path):
        if is_read_only_path(p, cfg):
            raise CaptureError(f"{p} is in a read-only area; merging would write or remove it.")
    keep_raw = read_file_text(os.path.join(cfg["vault"], keep_path))
    absorb_raw = read_file_text(os.path.join(cfg["vault"], absorb_path))
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        referrers = [r for r in _referrers(db, absorb_path) if r != keep_path]
    finally:
        db.close()
    out = {"apply": apply, "keep": {"path": keep_path, "hash": content_hash(keep_raw)},
           "absorb": {"path": absorb_path, "hash": content_hash(absorb_raw)},
           "referrers": _plan_referrers(cfg, referrers, absorb_path, keep_path)}
    out["read_only_referrers"] = [r["path"] for r in out["referrers"] if r.get("read_only")]
    if not apply:
        out["keep"]["text"] = keep_raw
        out["absorb"]["text"] = absorb_raw
        out["draft"] = merge_draft(keep_raw, absorb_raw, keep_path, absorb_path)
        return out
    if not text or not text.strip():
        raise CaptureError("merge --apply needs the merged note text (--file PATH or --file -).")
    if expect_keep and expect_keep != out["keep"]["hash"] or expect_absorb and expect_absorb != out["absorb"]["hash"]:
        return {"error": "changed", "message": "A note changed after the merge was prepared; prepare it again.",
                "keep": out["keep"], "absorb": out["absorb"]}
    if not FM_RE.match(text):
        raise CaptureError("The merged text has no front matter.")
    # Links from the merged text to the absorbed note would dangle: drop them.
    merged, _ = retarget_text(text, absorb_path, None)
    from .edit import _validate_links
    _validate_links(parse_note(merged)["links"], parse_note(keep_raw)["links"])
    _write(cfg, keep_path, _stamp_updated(_dedupe_links(merged)))
    changed, _ = _rewrite_referrers(cfg, referrers, absorb_path, keep_path)
    out["trashed_to"] = _trash(cfg, absorb_path)
    db = open_db(cfg["db"])
    try:
        with db.transaction():
            _forget(db, absorb_path)
            _mark_stale(db, referrers)
    finally:
        db.close()
    out["rewritten"] = changed
    out["indexed"] = _reindex(cfg, [keep_path, *referrers])["indexed"]
    out["merged"] = True
    return out


# ── supersession pairs ───────────────────────────────────────────────────────


def supersessions(cfg) -> dict:
    """Every (newer, older) pair recorded by a `supersedes` link, its `superseded-by` inverse or the
    `supersedes:` field, with both notes described, newest pairs first."""
    from .staleness import _frontmatter_supersedes
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        sources: dict = {}
        for r in db.all("SELECT src_path, dst_path FROM edges WHERE rel = 'supersedes'"):
            sources.setdefault((r["src_path"], r["dst_path"]), set()).add("supersedes link")
        for r in db.all("SELECT src_path, dst_path FROM edges WHERE rel = 'superseded-by'"):
            sources.setdefault((r["dst_path"], r["src_path"]), set()).add("superseded-by link")
        for new, old in _frontmatter_supersedes(cfg, db):
            sources.setdefault((new, old), set()).add("supersedes field")
        nodes = {r["path"]: r for r in db.all(
            "SELECT path, title, type, status, confidence, updated_at, word_count FROM nodes")}
    finally:
        db.close()

    def describe(p):
        n = nodes[p]
        return {"path": p, "title": n["title"], "type": n["type"] or None, "status": n["status"],
                "confidence": n["confidence"], "words": n["word_count"], "read_only": is_read_only_path(p, cfg)}
    pairs = []
    for (new, old), src in sources.items():
        if new == old or new not in nodes or old not in nodes:
            continue
        pairs.append({"newer": describe(new), "older": describe(old), "sources": sorted(src),
                      "mergeable": not (is_read_only_path(new, cfg) or is_read_only_path(old, cfg)),
                      "_t": str(nodes[new]["updated_at"] or "")})
    pairs.sort(key=lambda p: p["_t"], reverse=True)
    for p in pairs:
        p.pop("_t")
    return {"count": len(pairs), "pairs": pairs}


# ── inbox ────────────────────────────────────────────────────────────────────


def _folder(path: str) -> str:
    return path.rsplit("/", 1)[0] if "/" in path else ""


def inbox(cfg, note=None, limit=None, neighbours: bool = False) -> dict:
    """Notes in the inbox folder with suggested destinations. A suggestion is scored from the folders
    of the notes it links to and from (by link weight), the folder capture would route it to (memory
    notes by project), and — for one note, or with `neighbours` — the folders of its nearest notes by
    meaning. The inbox itself and read-only areas are never suggested."""
    box = (cfg.get("inboxDir") or "0-Inbox").strip("/")
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        if note:
            target = _resolve(cfg, note)
            rows = db.all("SELECT path, title, type, status, keywords, projects, created, summary FROM nodes WHERE path = ?",
                          target)
        else:
            rows = db.all("SELECT path, title, type, status, keywords, projects, created, summary FROM nodes "
                          "WHERE path LIKE ? ORDER BY created DESC, path", f"{box}/%")
        folders = sorted({_folder(r["path"]) for r in db.all("SELECT path FROM nodes")})
        out_edges = {}
        for r in db.all("SELECT src_path, dst_path, weight FROM edges WHERE src_path LIKE ? OR dst_path LIKE ?",
                        f"{box}/%", f"{box}/%"):
            out_edges.setdefault(r["src_path"], []).append((r["dst_path"], r["weight"]))
            out_edges.setdefault(r["dst_path"], []).append((r["src_path"], r["weight"]))
        if note:
            for r in db.all("SELECT src_path, dst_path, weight FROM edges WHERE src_path = ? OR dst_path = ?",
                            target, target):
                other = r["dst_path"] if r["src_path"] == target else r["src_path"]
                out_edges.setdefault(target, []).append((other, r["weight"]))
    finally:
        db.close()
    folder_set = set(folders)
    daily = (cfg.get("dailyDir") or "DailyNotes").strip("/")
    usable = lambda f: f and f in folder_set and f != box and not f.startswith(box + "/") \
        and f != daily and not f.startswith(daily + "/") \
        and not is_read_only_path(f + "/", cfg) and not f.startswith(TRASH_DIR)

    emb = None
    if note or neighbours:
        from .vectors import Embedder
        emb = Embedder(cfg)
    import json as _json
    notes = []
    try:
        for r in rows[: int(limit)] if limit else rows:
            scores: dict = {}
            why: dict = {}

            def vote(f, s, reason):
                if usable(f):
                    scores[f] = scores.get(f, 0) + s
                    why.setdefault(f, [])
                    if reason not in why[f]:
                        why[f].append(reason)
            for other, w in out_edges.get(r["path"], []):
                vote(_folder(other), float(w or 0.25), "linked notes")
            projects = _json.loads(r["projects"] or "[]") if isinstance(r["projects"], str) else (r["projects"] or [])
            if (r["type"] or "") in ("memory", "decision", "troubleshooting"):
                mem = cfg.get("memoryDir", "Memory").strip("/")
                vote(f"{mem}/{projects[0]}" if projects else mem, 1.0, "capture routing for its type and project")
            if emb is not None and emb.available:
                try:
                    vec_row = None
                    vdb = open_db(cfg["db"], readonly=True, create=False)
                    try:
                        vec_row = vdb.get("SELECT vec FROM note_vectors WHERE path = ?", r["path"])
                    finally:
                        vdb.close()
                    if vec_row and vec_row.get("vec"):
                        vec = vec_row["vec"]
                        hits = emb.search(cfg["db"], vector=bytes(vec), table="notes", k=12,
                                          exclude=[r["path"]])["hits"]
                        for h in hits:
                            if h["score"] >= 0.75:
                                vote(_folder(h["path"]), (h["score"] - 0.7) * 3, "similar notes")
                except Exception:
                    pass
            ranked = sorted(scores.items(), key=lambda kv: -kv[1])[:4]
            notes.append({"path": r["path"], "title": r["title"], "type": r["type"] or None, "status": r["status"],
                          "keywords": _json.loads(r["keywords"] or "[]") if isinstance(r["keywords"], str) else r["keywords"],
                          "projects": projects, "created": r["created"], "summary": r["summary"],
                          "suggestions": [{"folder": f, "score": round(s, 3), "why": why[f]} for f, s in ranked]})
    finally:
        if emb is not None:
            emb.close()
    return {"inbox": box, "count": len(notes), "total": len(rows), "notes": notes,
            "folders": [f for f in folders if usable(f)]}


# ── the global keyword and tag lists ─────────────────────────────────────────

_LIST_FILES = {"keyword": "KEYWORDS.md", "tag": "tags.md"}
_ROW = {
    "keyword": re.compile(r"^\|\s*([a-z0-9][a-z0-9._-]*)\s*\|\s*([^|]*)\|\s*([^|]*)\|\s*$"),
    "tag": re.compile(r"^\|\s*`?#([A-Za-z0-9][\w./-]*)`?\s*\|\s*([^|]*)\|\s*$"),
}


def _list_path(cfg, kind):
    return os.path.join(cfg["vault"], _LIST_FILES[kind])


def declarations(cfg, kind) -> list[dict]:
    """Rows of KEYWORDS.md (keyword | n | scope) or tags.md (`#tag` | description), with their section."""
    try:
        text = read_file_text(_list_path(cfg, kind))
    except OSError:
        return []
    section, out = "", []
    for line in text.split("\n"):
        if line.startswith("#"):
            section = line.lstrip("#").strip()
            continue
        m = _ROW[kind].match(line.rstrip())
        if not m or m.group(1) in ("keyword", "Tag", "tag"):
            continue
        desc = (m.group(3) if kind == "keyword" else m.group(2)).strip()
        out.append({"term": m.group(1).lower(), "description": desc, "section": section})
    return out


def terms(cfg, kind) -> dict:
    """The inventory (notes carrying each term) joined with the declared list."""
    table = "keywords" if kind == "keyword" else "tags"
    col = "keyword" if kind == "keyword" else "tag"
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        counts = {r["t"]: r["n"] for r in db.all(f"SELECT {col} AS t, COUNT(*) AS n FROM {table} GROUP BY {col}")}
    finally:
        db.close()
    decl = {d["term"]: d for d in declarations(cfg, kind)}
    rows = []
    for t in sorted(set(counts) | set(decl)):
        d = decl.get(t)
        rows.append({"term": t, "notes": counts.get(t, 0), "declared": d is not None,
                     "description": d["description"] if d else "", "section": d["section"] if d else ""})
    return {"kind": kind, "file": _LIST_FILES[kind], "sections": sorted({d["section"] for d in decl.values()}),
            "count": len(rows), "terms": rows}


def _format_row(kind, term, description, n=0):
    return f"| {term} | {n} | {description} |" if kind == "keyword" else f"| `#{term}` | {description} |"


def declare(cfg, kind, term, description="", section=None, remove=False, rename_to=None) -> dict:
    """Add, update, rename or remove one row of the declared list; nothing else in the file changes."""
    rel = _LIST_FILES[kind]
    _assert_writable(rel, cfg)
    path = _list_path(cfg, kind)
    text = read_file_text(path) if os.path.isfile(path) else ""
    term = term.lower().lstrip("#")
    lines = text.split("\n")
    idx = None
    for i, line in enumerate(lines):
        m = _ROW[kind].match(line.rstrip())
        if m and m.group(1).lower() == term:
            idx = i
            break
    if remove:
        if idx is None:
            return {"changed": False, "term": term, "reason": "not declared"}
        del lines[idx]
    elif rename_to:
        if idx is None:
            return {"changed": False, "term": term, "reason": "not declared"}
        m = _ROW[kind].match(lines[idx].rstrip())
        n = m.group(2).strip() if kind == "keyword" else ""
        old_desc = (m.group(3) if kind == "keyword" else m.group(2)).strip()
        lines[idx] = _format_row(kind, rename_to.lower().lstrip("#"), old_desc, n or 0)
    elif idx is not None:
        m = _ROW[kind].match(lines[idx].rstrip())
        n = m.group(2).strip() if kind == "keyword" else 0
        lines[idx] = _format_row(kind, term, description, n)
    else:
        row = _format_row(kind, term, description)
        # After the last row of the named section (or of the last table), else at the end.
        insert_at, in_section = None, section is None
        for i, line in enumerate(lines):
            if line.startswith("#"):
                in_section = section is None or line.lstrip("#").strip().lower() == (section or "").lower()
            elif in_section and _ROW[kind].match(line.rstrip()):
                insert_at = i + 1
        if insert_at is None:
            if section:
                lines += ["", f"## {section}", "",
                          "| keyword | n | scope |" if kind == "keyword" else "| Tag | Description |",
                          "|---|---|---|" if kind == "keyword" else "|---|---|"]
            insert_at = len(lines)
            while insert_at > 0 and lines[insert_at - 1] == "" and not section:
                insert_at -= 1
        lines.insert(insert_at, row)
    new = "\n".join(lines)
    if new == text:
        return {"changed": False, "term": term}
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(new)
    _reindex(cfg, [rel])
    return {"changed": True, "term": term, "file": rel}


def rename_term(cfg, kind, old, new=None, apply=False) -> dict:
    """Rename a keyword or tag in every writable note's front matter (`new` None: remove it), and in
    the declared list. Notes in read-only areas are reported, not changed."""
    old = old.lower().lstrip("#")
    new = new.lower().lstrip("#") if new else None
    table, col = ("keywords", "keyword") if kind == "keyword" else ("tags", "tag")
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        paths = [r["path"] for r in db.all(f"SELECT path FROM {table} WHERE {col} = ? ORDER BY path", old)]
    finally:
        db.close()
    writable = [p for p in paths if not is_read_only_path(p, cfg)]
    out = {"apply": apply, "kind": kind, "from": old, "to": new, "notes": writable,
           "read_only": [p for p in paths if p not in writable], "declared": any(
               d["term"] == old for d in declarations(cfg, kind))}
    if not apply:
        return out
    field = "keywords" if kind == "keyword" else "tags"
    changed, inline_only = [], []
    for p in writable:
        abs_p = os.path.join(cfg["vault"], p)
        raw = read_file_text(abs_p)
        if not FM_RE.match(raw):
            inline_only.append(p)
            continue
        fm = parse_note(raw)["frontmatter"]
        current = extract_keywords(fm) if kind == "keyword" else _current_tags(fm)
        if old not in current:
            inline_only.append(p)   # a body #tag: the text is left as written
            continue
        values = []
        for v in current:
            v2 = new if v == old else v
            if v2 and v2 not in values:
                values.append(v2)
        _write(cfg, p, _stamp_updated(_set_field(raw, field, values)))
        changed.append(p)
    if out["declared"]:
        has_new = new and any(d["term"] == new for d in declarations(cfg, kind))
        if new and not has_new:
            declare(cfg, kind, old, rename_to=new)
        else:
            declare(cfg, kind, old, remove=True)
    out["changed"] = changed
    out["inline_only"] = inline_only
    out["indexed"] = _reindex(cfg, changed)["indexed"] if changed else 0
    return out
