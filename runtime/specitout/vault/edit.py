"""`vg edit` — replace an existing note through the capture write path (R-VAULT-034).

The app's note editor (R-NOTE-006) saves through here so that every rule that binds an
agent's capture binds a person's edit too: the read-only guard, the closed vocabulary and
the `relates-to` cap, reciprocal links for strong added links, `updated`, and indexing
before returning. The `--expect` hash is what lets an editor that held a note open for
minutes save without overwriting a capture made meanwhile.

The new text is written as given — only the `updated` line is touched — so an edit
round-trips without reformatting anything its author did not change.
"""

from __future__ import annotations

import hashlib
import os
import re

from ..config import is_read_only_path
from .capture import (CaptureError, _add_backlinks, _assert_writable, _check_relates_to, _reindex,
                      check_link_targets, today)
from .db import open_db
from .frontmatter import FM_RE, parse_note, serialize_frontmatter, strip_wikilink
from .jscompat import js_str, truthy
from .query import resolve_path
from .semantics import RELATIONS, normalize_rel


def content_hash(text: str) -> str:
    """The same digest the indexer stores as `content_hash`, over the file as written."""
    return hashlib.sha1(text.encode("utf-8", errors="surrogatepass")).hexdigest()[:16]


def read_file_text(abs_path: str) -> str:
    with open(abs_path, "rb") as fh:
        return fh.read().decode("utf-8", errors="replace")


_UPDATED_LINE = re.compile(r"(?m)^updated:[^\r\n]*$")


def _stamp_updated(text: str) -> str:
    """Set `updated` to today, changing nothing else in the front matter."""
    m = FM_RE.match(text)
    stamp = f"updated: {today()}"
    if not m:
        return serialize_frontmatter({"updated": today()}) + "\n\n" + text
    fm = m.group(1)
    if _UPDATED_LINE.search(fm):
        new_fm = _UPDATED_LINE.sub(stamp, fm, count=1)
    else:
        # Insert before a `links:` block so the block stays last, as capture writes it.
        links_at = re.search(r"(?m)^links:", fm)
        if links_at:
            new_fm = fm[:links_at.start()] + stamp + "\n" + fm[links_at.start():]
        else:
            new_fm = fm + "\n" + stamp
    return text[:m.start(1)] + new_fm + text[m.end(1):]


def _link_key(link) -> tuple:
    return (strip_wikilink(link["target"]).lower(), link["rel"])


def _validate_links(new_links, old_links):
    """Refuse a link outside the vocabulary, or a strong relates-to, before anything is
    written (R-VAULT-017). Only links this edit adds or changes are judged: a note written
    before the vocabulary tightened stays editable, but an edit cannot introduce a breach."""
    old = {(_link_key(l), l["weight"], l.get("relRaw")) for l in old_links}
    for link in new_links:
        if (_link_key(link), link["weight"], link.get("relRaw")) in old:
            continue
        raw = link.get("relRaw")
        if truthy(raw) and not link.get("relValid", True):
            raise CaptureError(
                f"link to {link['target']}: '{js_str(raw)}' is not in the vocabulary "
                f"({', '.join(sorted(RELATIONS))}); see `vg vocab`.")
        _check_relates_to(link["target"], raw, link["rel"], link["weight"])


def compose_from_json(front_matter: dict, body) -> str:
    """`--json {front_matter, body}`: the front matter as fields (with `links` a list of
    {target, rel, weight, note}) and the body as markdown."""
    fields = dict(front_matter or {})
    links = []
    for l in fields.pop("links", None) or []:
        if isinstance(l, dict) and truthy(l.get("target")):
            rel, _, _ = normalize_rel(l.get("rel"))
            # Keep the raw relation so an out-of-vocabulary one is refused, not coerced.
            links.append({"target": l["target"], "rel": l.get("rel") or rel,
                          "weight": l.get("weight"), "note": l.get("note") or ""})
    fm = serialize_frontmatter(fields, links)
    body_text = js_str(body) if body is not None else ""
    separator = "\n" if body_text.startswith("\n") else "\n\n"
    return f"{fm}{separator}{body_text}"


def edit_note(cfg, path_input, new_text, expect, backlink=True, allow_dangling=False,
              allow_similar=False) -> dict:
    if not truthy(expect):
        return {"error": "edit requires --expect <hash> (the `hash` from `vg read --raw`)"}
    if new_text is None:
        return {"error": "edit requires the new note text (--file PATH, --file - or --json)"}
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        rel_path = resolve_path(db, path_input)
    finally:
        db.close()
    if not rel_path:
        return {"error": f"Note not found: {js_str(path_input)}"}
    # Refuse a read-only note before even looking at it (R-VAULT-019).
    if is_read_only_path(rel_path, cfg):
        _assert_writable(rel_path, cfg)
    abs_path = os.path.join(cfg["vault"], rel_path)
    if not os.path.isfile(abs_path):
        # An edit never creates a note.
        return {"error": f"Note not found: {rel_path}"}

    current = read_file_text(abs_path)
    current_hash = content_hash(current)
    if current_hash != js_str(expect):
        return {"error": "changed", "path": rel_path, "hash": current_hash,
                "message": "The note changed after it was read; re-read it and reapply the edit."}

    old = parse_note(current)
    new = parse_note(new_text)
    _validate_links(new["links"], old["links"])
    # Only links this edit adds are checked, so a note holding an old dangling link stays
    # editable (R-VAULT-039).
    prior = {_link_key(l) for l in old["links"]}
    check_link_targets(cfg, [l for l in new["links"] if _link_key(l) not in prior], allow_dangling)

    text = _stamp_updated(new_text)
    _assert_writable(rel_path, cfg)
    from .vectors import write_check   # R-VAULT-046: an edit may not turn a note into a copy of another
    check = write_check(cfg, text, exclude=[rel_path], allow_similar=allow_similar)
    if "refuse" in check:
        return {"error": check["refuse"], "path": rel_path, "similar": check.get("similar")}
    with open(abs_path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)

    old_keys = {_link_key(l) for l in old["links"]}
    new_keys = {_link_key(l) for l in new["links"]}
    added = [l for l in new["links"] if _link_key(l) not in old_keys]
    removed = len(old_keys - new_keys)
    title = new["frontmatter"].get("title") or old["frontmatter"].get("title") or rel_path
    # Removing a link never removes the target's reciprocal (R-VAULT-034).
    backlinked = _add_backlinks(cfg, rel_path, added, title) if backlink else []
    index_result = _reindex(cfg, [rel_path, *backlinked])
    return {"status": "updated", "path": rel_path, "hash": content_hash(text),
            "links_added": len(added), "links_removed": removed,
            "backlinked": backlinked, "indexed": index_result["indexed"]}
