"""`vg meta` — change a note's keywords and tags in place (R-VAULT-038).

A note captured without keywords is invisible to scoped queries (R-VAULT-018), and `vg edit`
(R-VAULT-034) replaces a whole note against a content hash: an editor's tool, not a one-line
fix. This rewrites only the `keywords:` and `tags:` lines (and `updated`), so a metadata fix
never reformats the rest of the note.
"""

from __future__ import annotations

import os
import re

from ..config import is_read_only_path
from .capture import NO_KEYWORDS_WARNING, CaptureError, _assert_writable, _reindex
from .db import open_db
from .edit import _stamp_updated, read_file_text
from .frontmatter import FM_RE, extract_keywords, parse_note, quote_if_needed
from .jscompat import js_str
from .query import resolve_path

_DECLARED_ROW = re.compile(r"(?m)^\|\s*([a-z0-9][a-z0-9._-]*)\s*\|")


def _clean_keywords(values) -> list[str]:
    out = []
    for v in values or []:
        k = js_str(v).strip().lower()
        if k and k not in out:
            out.append(k)
    return out


def _clean_tags(values) -> list[str]:
    out = []
    for v in values or []:
        t = re.sub(r"\A#", "", js_str(v).strip()).lower()
        if t and t not in out:
            out.append(t)
    return out


def _current_tags(frontmatter: dict) -> list[str]:
    raw = frontmatter.get("tags")
    entries = raw if isinstance(raw, list) else ([raw] if raw else [])
    return _clean_tags(entries)


def _field_pattern(key: str) -> re.Pattern:
    """The field's line, plus any indented block-list items that follow it."""
    return re.compile(rf"(?m)^{key}:[^\r\n]*(?:\r?\n[ \t]+-[^\r\n]*)*")


def _set_field(text: str, key: str, values: list[str]) -> str:
    """Replace one front-matter list field, leaving every other line as it was. An empty list
    removes the field, as capture never writes an empty one."""
    m = FM_RE.match(text)
    fm = m.group(1)
    line = f"{key}: [{', '.join(quote_if_needed(v) for v in values)}]" if values else None
    pat = _field_pattern(key)
    found = pat.search(fm)
    if found:
        if line is None:
            s, e = found.span()
            if fm[e:e + 2] == "\r\n":
                e += 2
            elif fm[e:e + 1] == "\n":
                e += 1
            elif s > 0 and fm[s - 1] == "\n":
                s -= 2 if fm[s - 2:s] == "\r\n" else 1
            new_fm = fm[:s] + fm[e:]
        else:
            new_fm = fm[:found.start()] + line + fm[found.end():]
    elif line is None:
        return text
    else:
        links_at = re.search(r"(?m)^links:", fm)
        new_fm = fm[:links_at.start()] + line + "\n" + fm[links_at.start():] if links_at else fm + "\n" + line
    return text[:m.start(1)] + new_fm + text[m.end(1):]


def declared_keywords(cfg) -> set[str]:
    path = os.path.join(cfg["vault"], "KEYWORDS.md")
    try:
        text = read_file_text(path)
    except OSError:
        return set()
    return {k for k in _DECLARED_ROW.findall(text) if k != "keyword"}


def meta_note(cfg, path_input, add_keywords=None, remove_keywords=None, add_tags=None, remove_tags=None) -> dict:
    add_kw, rm_kw = _clean_keywords(add_keywords), _clean_keywords(remove_keywords)
    add_tg, rm_tg = _clean_tags(add_tags), _clean_tags(remove_tags)
    if not (add_kw or rm_kw or add_tg or rm_tg):
        raise CaptureError("meta needs a change: --add-keywords, --remove-keywords, --add-tags or --remove-tags")

    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        rel_path = resolve_path(db, path_input)
        indexed = db.get("SELECT path FROM nodes WHERE path = ?", rel_path) if rel_path else None
        carried = {r["keyword"] for r in db.all("SELECT DISTINCT keyword FROM keywords")}
    finally:
        db.close()
    abs_path = os.path.join(cfg["vault"], rel_path) if rel_path else ""
    if not rel_path or not indexed or not os.path.isfile(abs_path):
        raise CaptureError(f"Note not found: {js_str(path_input)}. meta never creates a note; "
                           "capture it first.")
    if is_read_only_path(rel_path, cfg):
        _assert_writable(rel_path, cfg)

    text = read_file_text(abs_path)
    if not FM_RE.match(text):
        raise CaptureError(f"{rel_path} has no front matter to change")
    fm = parse_note(text)["frontmatter"]
    old_kw, old_tags = extract_keywords(fm), _current_tags(fm)

    unchanged = [f"keyword {k} already present" for k in add_kw if k in old_kw]
    unchanged += [f"keyword {k} not present" for k in rm_kw if k not in old_kw]
    unchanged += [f"tag {t} already present" for t in add_tg if t in old_tags]
    unchanged += [f"tag {t} not present" for t in rm_tg if t not in old_tags]

    new_kw = [k for k in old_kw if k not in rm_kw] + [k for k in add_kw if k not in old_kw and k not in rm_kw]
    new_tags = [t for t in old_tags if t not in rm_tg] + [t for t in add_tg if t not in old_tags and t not in rm_tg]

    result = {
        "path": rel_path,
        "changed": new_kw != old_kw or new_tags != old_tags,
        "keywords": new_kw,
        "tags": new_tags,
        "added": {"keywords": [k for k in new_kw if k not in old_kw], "tags": [t for t in new_tags if t not in old_tags]},
        "removed": {"keywords": [k for k in old_kw if k not in new_kw], "tags": [t for t in old_tags if t not in new_tags]},
        "unchanged": unchanged,
        "reindexed": False,
    }
    warnings = []
    unknown = [k for k in result["added"]["keywords"] if k not in carried and k not in declared_keywords(cfg)]
    if unknown:
        warnings.append(f"Keyword(s) {', '.join(unknown)} carried by no other note and not in KEYWORDS.md: "
                        "check the spelling, or declare them in KEYWORDS.md.")
    if not new_kw:
        warnings.append(NO_KEYWORDS_WARNING)
    if warnings:
        result["warning"] = " ".join(warnings)

    if not result["changed"]:
        return result
    new_text = text
    if new_kw != old_kw:
        new_text = _set_field(new_text, "keywords", new_kw)
    if new_tags != old_tags:
        new_text = _set_field(new_text, "tags", new_tags)
    new_text = _stamp_updated(new_text)
    _assert_writable(rel_path, cfg)
    with open(abs_path, "w", encoding="utf-8", newline="") as fh:
        fh.write(new_text)
    _reindex(cfg, [rel_path])
    result["reindexed"] = True
    return result
