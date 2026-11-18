"""Superseded notes stop ranking as current (vault assessment 2026-11-18).

Retrieval hides a note whose `status` is `superseded` or `wrong`. Until now nothing set that status:
`--supersedes <old>` wrote the new note's front matter and the policy's `<old>:supersedes:0.9` link, but
the old note kept `status: active`, so it ranked beside its replacement (measured 2026-11-18: 69 of 72
`supersedes` targets active, 37 of them memory notes; a scoped query returned two superseded memory
notes among its three matches).

Two parts:
- `mark_superseded`: the write itself. `capture`, `memory` and `trouble` call it for every note named in
  `--supersedes`, so correcting the record also retires the old note.
- `backfill`: the notes already affected. Dry run by default; `--apply` writes. Only the note types that
  record a finding (memory, decision, troubleshooting) are changed by default, because a `supersedes`
  link between reference notes often records technology succession (swift-observation supersedes
  swift-combine): the older note still describes the older technology correctly. `--types all` widens it.

Only the `status:` line (and `updated:`) changes; read-only areas are never written.
"""
from __future__ import annotations

import os
import re

from ..config import is_read_only_path
from .db import open_db
from .edit import _stamp_updated, read_file_text
from .frontmatter import FM_RE, parse_note

FINDING_TYPES = ("memory", "decision", "troubleshooting")
_STATUS_LINE = re.compile(r"(?m)^status:[^\r\n]*$")


def set_status_text(text: str, status: str) -> str:
    """The note with its `status:` line set, nothing else in the front matter changed but `updated`."""
    m = FM_RE.match(text)
    if not m:
        return text
    fm = m.group(1)
    line = f"status: {status}"
    if _STATUS_LINE.search(fm):
        new_fm = _STATUS_LINE.sub(line, fm, count=1)
    else:
        links_at = re.search(r"(?m)^links:", fm)
        new_fm = fm[:links_at.start()] + line + "\n" + fm[links_at.start():] if links_at else fm + "\n" + line
    return _stamp_updated(text[:m.start(1)] + new_fm + text[m.end(1):])


def _write_status(cfg, rel_path: str, status: str = "superseded") -> bool:
    abs_path = os.path.join(cfg["vault"], rel_path)
    if is_read_only_path(rel_path, cfg) or not os.path.isfile(abs_path):
        return False
    raw = read_file_text(abs_path)
    new = set_status_text(raw, status)
    if new == raw:
        return False
    with open(abs_path, "w", encoding="utf-8", newline="") as fh:
        fh.write(new)
    return True


def mark_superseded(cfg, targets, by_path: str) -> dict:
    """Set `status: superseded` on each note in `targets` (names, slugs or paths) that `by_path` replaces.
    Returns {"superseded": [paths changed], "skipped": [{target, reason}]}; the caller reindexes."""
    from .capture import _existing_path
    changed, skipped = [], []
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        resolved = [(t, _existing_path(db, t)) for t in targets or []]
        status_of = {r["path"]: r["status"] for r in db.all("SELECT path, status FROM nodes")}
    finally:
        db.close()
    for target, path in resolved:
        if not path:
            skipped.append({"target": target, "reason": "not a note in the vault"})
        elif path == by_path:
            skipped.append({"target": target, "reason": "a note cannot supersede itself"})
        elif is_read_only_path(path, cfg):
            skipped.append({"target": path, "reason": "read-only area"})
        elif status_of.get(path) in ("superseded", "wrong"):
            skipped.append({"target": path, "reason": f"already {status_of[path]}"})
        elif _write_status(cfg, path):
            changed.append(path)
    return {"superseded": changed, "skipped": skipped}


def _frontmatter_supersedes(cfg, db) -> list[tuple[str, str]]:
    """(new, old) pairs named in a note's `supersedes:` front matter, which the index does not keep as an
    edge. Only notes whose text mentions the field are parsed."""
    from .capture import _existing_path
    out = []
    for r in db.all("SELECT path FROM nodes"):
        abs_path = os.path.join(cfg["vault"], r["path"])
        try:
            raw = read_file_text(abs_path)
        except OSError:
            continue
        if "supersedes:" not in raw[:4000]:
            continue
        val = parse_note(raw)["frontmatter"].get("supersedes")
        for t in (val if isinstance(val, list) else [val] if val else []):
            old = _existing_path(db, t)
            if old and old != r["path"]:
                out.append((r["path"], old))
    return out


def backfill(cfg, apply: bool = False, types=FINDING_TYPES) -> dict:
    """Notes another note supersedes (a `supersedes` link, its `superseded-by` inverse, or the
    `supersedes:` field) that still carry an active status. Dry run unless `apply`."""
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        pairs = {(r["src_path"], r["dst_path"]) for r in db.all(
            "SELECT src_path, dst_path FROM edges WHERE rel = 'supersedes'")}
        pairs |= {(r["dst_path"], r["src_path"]) for r in db.all(
            "SELECT src_path, dst_path FROM edges WHERE rel = 'superseded-by'")}
        pairs |= set(_frontmatter_supersedes(cfg, db))
        nodes = {r["path"]: r for r in db.all("SELECT path, title, type, status FROM nodes")}
    finally:
        db.close()
    by_old: dict = {}
    for new, old in pairs:
        if old in nodes and new in nodes and new != old:
            by_old.setdefault(old, []).append(new)
    candidates, left = [], []
    for old, news in sorted(by_old.items()):
        n = nodes[old]
        if n["status"] in ("superseded", "wrong"):
            continue
        entry = {"path": old, "type": n["type"] or None, "status": n["status"], "superseded_by": sorted(news)}
        if is_read_only_path(old, cfg):
            entry["reason"] = "read-only area"
            left.append(entry)
        elif types != "all" and (n["type"] or "") not in types:
            entry["reason"] = f"type {n['type'] or '(none)'} is not a finding type: may be technology succession"
            left.append(entry)
        else:
            candidates.append(entry)
    out = {"apply": apply, "types": "all" if types == "all" else list(types),
           "to_mark": len(candidates), "left_for_curator": len(left), "notes": candidates, "left": left}
    if apply and candidates:
        from .indexer import index_vault
        changed = [c["path"] for c in candidates if _write_status(cfg, c["path"])]
        out["changed"] = changed
        out["indexed"] = index_vault(cfg, paths=changed, quiet=True)["indexed"] if changed else 0
    return out
