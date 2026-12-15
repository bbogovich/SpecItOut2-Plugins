"""Page notes (R-DOC-008..010). Re-exported by `api`."""

from __future__ import annotations

import contextlib

from . import index as idx
from . import model as m
from ._ctx import (Context,
                   _check_anchor_site,
                   _ensure_indexed,
                   _note_msg,
                   _promote_types,
                   _row_summary,
                   _single_line,
                   now)
from .issue_write import create
from .store import Doc, LocalStore, note_filename


# ── page notes (R-DOC-008..010) ─────────────────────────────────────────────
#
# A note is a comment on a page of a project's documentation site — the specification's, or an
# implementation's — that is not an issue. It lives on the `issues` branch of the project whose
# site it was made on, under notes/, is written once, and carries no lifecycle. The one change
# ever made to it is `promoted-to`, set once, by promotion (R-DOC-010).

def _reindex_note(ctx: Context, p, store: LocalStore, n: int) -> None:
    """As `_reindex_one`, for a note: never raises once the note is committed."""
    try:
        with ctx.conn:
            idx.register_project(ctx.conn, p)
            idx.upsert_note(ctx.conn, p.key, store.read_note(n))
    except Exception as err:   # noqa: BLE001 — the commit is the mutation; the index is a cache
        import sys
        print(f"sio: note index update failed after commit ({err}); next read reindexes notes",
              file=sys.stderr)


def _fresh_notes(ctx: Context, p, store: LocalStore) -> None:
    """Reindex notes if the index disagrees with the branch. Counting the directory costs a
    listing, not a read of each note."""
    if idx.note_count(ctx.conn, p.key) != len(store.note_ids()):
        with ctx.conn:
            idx.register_project(ctx.conn, p)
        idx.reindex_notes(ctx.conn, p.key, store)


def notes_list(ctx: Context, *, project=None, page: str) -> dict:
    page = m.valid_page(page)
    p = ctx.project(project)
    _ensure_indexed(ctx, p)
    _fresh_notes(ctx, p, ctx.store(p))
    notes = [idx.note_dict(r) for r in idx.note_rows(ctx.conn, p.key, page)]
    return {"project": p.name, "page": page, "count": len(notes), "notes": notes}


def notes_add(ctx: Context, *, project=None, page: str, anchor, body: str, actor=None) -> dict:
    actor = m.require_actor(actor)
    page = m.valid_page(page)
    anchor = m.validate_anchor(anchor)
    if anchor["page"] != page:
        raise m.IssueError(f"the anchor is on page {anchor['page']!r}, not {page!r}: a note is made on "
                           "the page its anchor points into")
    if not (body or "").strip():
        raise m.IssueError("a note body is required")
    p = ctx.project(project)
    _check_anchor_site(p, anchor)
    store = ctx.store(p)
    with store.locked():
        ids = store.note_ids()
        n = (ids[-1] + 1) if ids else 1
        values = {"id": n, "page": page, "anchor": anchor, "promoted-to": None,
                  "created": now(), "created-by": actor}
        commit = store.write_new_note(Doc(values=values, body=body), _note_msg("added", n, actor, page))
        _reindex_note(ctx, p, store, n)
    row = idx.note_row(ctx.conn, p.key, n)
    return {"created": idx.note_dict(row) if row else {"id": n, "page": page},
            "file": f"notes/{note_filename(n)}", "commit": commit}


def notes_edit(ctx: Context, *, project=None, n: int, body=None, actor=None) -> dict:
    """Always refused: a note is written once (R-DOC-010, local-issue-format.md#notes)."""
    actor = m.require_actor(actor)
    who = "agents never edit notes" if m.is_agent(actor) else "notes are never edited, by anyone"
    raise m.IssueError(f"note {n} cannot be edited: {who}. A reply or a correction is a new note on the "
                       "same anchor — `sio notes add` (R-DOC-010)")


def _refuse_promoted(note: Doc, n: int) -> None:
    if note.values.get("promoted-to") not in (None, ""):
        raise m.IssueError(f"note {n} was already promoted to issue #{note.values['promoted-to']}; "
                           "a note is promoted at most once")


def notes_promote(ctx: Context, *, project=None, n: int, issue_type: str, title: str,
                  labels=None, actor=None) -> dict:
    """Turn a note into an issue with the same anchor, linked both ways.

    Two mutations, so two commits: the issue is created (with `links: promoted-from note:N`),
    then the note's `promoted-to` is set. If the second step is interrupted, a retry finds the
    issue by its link and completes the promotion instead of filing a duplicate.
    """
    actor = m.require_actor(actor)
    title = _single_line(title)
    p = ctx.project(project)
    allowed = _promote_types(p.kinds)
    if issue_type not in allowed:
        raise m.IssueError(f"a note is promoted to one of {', '.join(allowed)} in {m._a(p.kind)} project, "
                           f"not {issue_type!r} (R-DOC-010)")
    _ensure_indexed(ctx, p)
    store = ctx.store(p)
    # A local project holds its lock across both commits, so two promotions of one note
    # cannot both file an issue. A forge project cannot (the issue is created remotely);
    # there, re-checking `promoted-to` under the lock is what stops the second.
    local = p.backend == "none"
    commits, resumed = [], False
    with (store.locked() if local else contextlib.nullcontext()):
        note = store.read_note(n)
        _refuse_promoted(note, n)
        issue_n = idx.promoted_from(ctx.conn, p.key, n)
        if issue_n is None:
            out = create(ctx, project=p.key, title=title, issue_type=issue_type, body=note.body,
                         labels=labels, anchor=note.values.get("anchor"),
                         links=[{"rel": "promoted-from", "target": f"note:{n}"}], actor=actor,
                         _held_store=store if local else None)
            issue_n = out["created"]["id"]
            commits.append(out.get("commit"))
        else:
            resumed = True
        with (contextlib.nullcontext() if local else store.locked()):
            _refuse_promoted(store.read_note(n), n)
            commits.append(store.set_note_promoted_to(
                n, issue_n, _note_msg(f"promoted to issue #{issue_n}", n, actor)))
            _reindex_note(ctx, p, store, n)
    row = idx.note_row(ctx.conn, p.key, n)
    result = {"note": idx.note_dict(row) if row else {"id": n, "promoted_to": issue_n},
              "issue": _row_summary(ctx, p.key, issue_n), "commits": [c for c in commits if c]}
    if resumed:
        result["resumed"] = f"issue #{issue_n} already linked from note:{n}; only promoted-to was set"
    return result
