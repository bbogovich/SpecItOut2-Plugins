"""Issue operations as plain functions — the single implementation behind the CLI and
the app's HTTP API (process/clients.md). Each returns a JSON-serialisable dict and
raises IssueError for anything the client refuses.

The `issues` branch is the source of truth for every project (R-ISSUE-006): writes go to it
under a lock, one commit per mutation, then the index is updated. On a forge-backed project
the write is then pushed; if the forge cannot be reached it stays on the branch, shown as
pending, and the next sync pushes it. Creating an issue is the exception: it reaches the
forge first, so the issue's id is the forge's number. Two-way sync is in `sync.py`.

This module is the facade every caller imports: it holds the reads (list, show, comments,
labels), forge label provisioning and sync, and re-exports every other public name from the
modules the operations live in, so `api.<name>` is unchanged for sio.py, the HTTP server,
migrate and the tests:

- `_ctx` — Context and the helpers the others share;
- `issue_write` — create, comment, label, edit, edit_comment, close, reopen, `_mutate_local`;
- `queue_api` — the work queue (queue, queue_check, enqueue, dispatch, start, finish, cancel, resume);
- `notes` — page notes (list, add, edit, promote).

The import order is a straight line, `_ctx` → `issue_write` → `queue_api`/`notes` → `api`.
"""

from __future__ import annotations

import json

from . import commits as commitsmod
from . import forge as forgemod
from . import index as idx
from . import migrate as migratemod
from . import model as m
from . import project as projmod
from . import sync as syncmod
from . import workqueue as wq
# Re-exports: every name `api` exported before the split stays importable from it.
from ._ctx import (Context, UNSET, _Unset, _check_anchor_site, _comment_dict, _commit_msg,  # noqa: F401
                   _ensure_indexed, _forge_label_names, _note_msg, _promote_types, _queue_entries,
                   _queue_guard, _queue_msg, _queue_written, _reindex_one, _require_forge_labels,
                   _row_summary, _single_line, now)
from .issue_write import (_check_topical, _comment_number_after_push, _current,  # noqa: F401
                          _feedback_applies, _finish_on_outcome, _mutate_local, _push_issue,
                          _state_conflicted, close, comment, create, edit, edit_comment, label,
                          reopen)
from .notes import (_fresh_notes, _refuse_promoted, _reindex_note, notes_add,  # noqa: F401
                    notes_edit, notes_list, notes_promote)
from .queue_api import (SETTLE_ACTOR, _move_entry, _settle, cancel, dispatch, enqueue,  # noqa: F401
                        queue, queue_check, queue_finish, queue_start, resume)
from .store import Doc, LocalStore, comment_filename, note_filename, read_doc  # noqa: F401


def list_issues(ctx: Context, *, project=None, workspace=None, state="open", label=None,
                issue_type=None, spec_ref=None, text=None, anchor_page=None, priority=None,
                sync_state=None, limit=200) -> dict:
    """Summaries only — never bodies. With `anchor_page`, only issues anchored to that spec
    page, each with its anchor, so the documentation view can place them (R-DOC-006).
    `sync_state` `pending` or `conflicted` narrows to issues with that two-way sync state."""
    if anchor_page is not None:
        anchor_page = m.valid_page(anchor_page)
    if sync_state not in (None, "pending", "conflicted"):
        raise m.IssueError("sync state must be pending or conflicted")
    keys = None
    if project:
        p = ctx.project(project)
        _ensure_indexed(ctx, p)
        keys = [p.key]
    if workspace:
        keys = (keys or []) + _workspace_keys(ctx, workspace)
    if keys is None:
        # No scope given: the current directory's project if it is one, else everything.
        try:
            p = ctx.project(None)
            _ensure_indexed(ctx, p)
            keys = [p.key]
        except m.IssueError:
            keys = None
    if state not in ("open", "closed", "all"):
        raise m.IssueError("state must be open, closed or all")
    items = idx.query(ctx.conn, project_keys=keys, state=state, label=label, issue_type=issue_type,
                      spec_ref=spec_ref, text=text, anchor_page=anchor_page, priority=priority,
                      sync_state=sync_state, limit=limit)
    out = {"count": len(items), "issues": items}
    if ctx.unsupported:
        out["unsupported"] = list(ctx.unsupported)
    return out


def provision_labels(ctx: Context, *, project=None, dry_run: bool = False) -> dict:
    """Create the labels the SDD lifecycle needs on a forge-backed project.

    Idempotent: a label that already exists is left exactly as it is, colour included —
    someone may have recoloured it deliberately, and this is not the authority on that.
    """
    p = ctx.project(project)
    if p.backend == "none":
        raise m.IssueError(f"{p.name} has no forge: labels come from .specitout/sdd.json "
                           "and need no provisioning")
    return _provision(p, forgemod.client_for(p), dry_run)


def _provision(p, client, dry_run: bool) -> dict:
    existing = {lab["name"] for lab in client.list_labels()}
    wanted = _forge_label_names(p)
    created, skipped = [], []
    for name in wanted:
        if name in existing:
            skipped.append(name)
            continue
        if dry_run:
            created.append(name)
            continue
        colour = m.LIFECYCLE_COLOURS.get(name, m.TOPICAL_COLOUR)
        description = ("lifecycle: see process/issue-labels.md" if name in m.LIFECYCLE
                       else "topical label")
        client.create_label(name, colour, description)
        created.append(name)
    return {"project": p.name, "backend": p.backend, "repo": f"{p.owner}/{p.repo}",
            "dry_run": dry_run, "created": created, "already_present": skipped,
            "count": len(wanted)}


def labels(ctx: Context, *, project=None) -> dict:
    """The project's topical labels, and the lifecycle labels its kind allows (R-ISSUE-009/010)."""
    p = ctx.project(project)
    kind = p.kind
    if p.backend == "none":
        topical, source = p.declared_labels(), "sdd.json"
    else:
        topical = [lab for lab in forgemod.client_for(p).list_labels() if lab["name"] not in m.LIFECYCLE]
        source = p.backend
    return {"project": p.name, "kind": kind, "source": source, "count": len(topical),
            "labels": topical, "lifecycle": list(m.kinds_lifecycle(p.kinds))}


def _workspace_keys(ctx: Context, workspace: str) -> list[str]:
    keys = set(idx.workspace_projects(ctx.conn, workspace))
    for ws in projmod.load_workspaces(ctx.workspaces_path or projmod.WORKSPACES_PATH):
        if workspace not in (ws.get("id"), ws.get("name")):
            continue
        paths = [(ws.get("specification") or {}).get("path")] + \
                [i.get("path") for i in ws.get("implementations") or []]
        for path in filter(None, paths):
            try:
                p = projmod.resolve(path, ctx.cfg, ctx.workspaces_path)
            except projmod.UnsupportedBackend as err:
                if err.details not in ctx.unsupported:
                    ctx.unsupported.append(err.details)
                continue
            except m.IssueError:
                continue   # a member not set up for SpecItOut has no issues to list
            _ensure_indexed(ctx, p)
            keys.add(p.key)
    if not keys:
        if ctx.unsupported:
            raise m.IssueError(f"workspace {workspace!r} has no project with a supported issue backend: "
                               + "; ".join(f"{u['project_root']} declares {u['backend']!r}, unsupported"
                                           for u in ctx.unsupported) + " (R-ISSUE-022)")
        raise m.IssueError(f"unknown workspace {workspace!r}, or none of its projects is configured")
    return sorted(keys)


def show(ctx: Context, *, project=None, n: int, full=False) -> dict:
    p = ctx.project(project)
    _ensure_indexed(ctx, p)
    out = _row_summary(ctx, p.key, n)
    row = idx.issue_row(ctx.conn, p.key, n)
    out.update({k: row[k] for k in ("state_reason", "spec_version", "created", "created_by",
                                     "modified", "closed", "closed_by", "forge", "forge_url")})
    out["modified_by"] = json.loads(row["modified_by"])
    out["links"] = json.loads(row["links"])
    # Derived from the queue on every read, never stored on the issue (R-ISSUE-015):
    # null when the issue holds no active entry.
    out["queue"] = wq.issue_queue_state(_queue_entries(ctx, p), n)
    declared = p.sdd.get("kind")
    if declared == "implementation" or (isinstance(declared, list) and "implementation" in declared
                                        and p.kind_for(row["type"]) == "implementation"):
        # Derived from git on every read, never stored as a label (R-ISSUE-029).
        out["commit_indicator"] = commitsmod.History(p.root, p.name).indicator(n, out["links"])
    if full:
        out["body"] = row["body"]
        out["thread"] = [_comment_dict(r) for r in idx.comment_rows(ctx.conn, p.key, n)]
    return out


def comments(ctx: Context, *, project=None, n: int) -> dict:
    p = ctx.project(project)
    _ensure_indexed(ctx, p)
    if idx.issue_row(ctx.conn, p.key, n) is None:
        raise m.IssueError(f"issue {n} does not exist")
    thread = [_comment_dict(r) for r in idx.comment_rows(ctx.conn, p.key, n)]
    return {"issue": n, "count": len(thread), "comments": thread}


def _targets(ctx: Context, project, workspace) -> list:
    if workspace:
        return [ctx.project(k) for k in _workspace_keys(ctx, workspace)]
    return [ctx.project(project)]


def sync(ctx: Context, *, project=None, workspace=None, reindex_only=False, pull_only=False) -> dict:
    """Local: reindex from the branch. Forge: two-way sync (R-ISSUE-024), then reindex.

    `reindex_only` rebuilds the index from the branches without any network access —
    the index is never a source of truth, so this always reproduces it. `pull_only` takes
    the forge's changes and pushes nothing, for diagnosis.

    A failure is recorded against the project, so its card can show it until a sync
    succeeds (R-ISSUE-026). A single project's failure is raised; in a workspace sync each
    project's failure is reported with it and the others still sync.
    """
    targets = _targets(ctx, project, workspace)
    results = []
    for p in targets:
        store = ctx.store(p)
        if p.backend == "none" or reindex_only:
            count = idx.reindex_project(ctx.conn, p, store)
            row = {"project": p.name, "backend": p.backend, "issues": count}
            det = migratemod.undecided(ctx, p)
            if det:      # reported, never acted on: the developer chooses (migrate, or forge --decline)
                row.update(forge_undecided=True, detected=det,
                           next=f"ask the developer: `sio issues migrate --to {det['backend']} --apply` "
                                "or `sio issues forge --decline`")
            results.append(row)
            continue
        try:
            results.append(_sync_forge_project(ctx, p, store, pull_only))
        except m.IssueError as err:
            idx.record_sync(ctx.conn, p, error=str(err))
            if len(targets) == 1:
                raise
            results.append({"project": p.name, "backend": p.backend, "error": str(err),
                            "status": idx.sync_status(ctx.conn, p.key)})
    out = {"synced": results}
    if ctx.unsupported:
        out["unsupported"] = list(ctx.unsupported)
    return out


def _sync_forge_project(ctx: Context, p, store: LocalStore, pull_only: bool) -> dict:
    client = forgemod.client_for(p)
    with syncmod.sync_lock(store):
        issues = client.list_issues()
        done = syncmod.sync_issues(store, p, client, issues, pull_only=pull_only,
                                   seen=idx.forge_seen(ctx.conn, p.key))
    count = idx.reindex_project(ctx.conn, p, store)
    idx.set_forge_seen(ctx.conn, p.key, done["marks"])
    summary = syncmod.summarise(done["reports"])
    errors = summary.pop("push_errors")
    # Reached the forge, but could not push everything: the card shows it, and the writes
    # stay pending for the next run.
    idx.record_sync(ctx.conn, p, error="; ".join(f"#{e['id']}: {e['error']}" for e in errors) or None)
    status = idx.sync_status(ctx.conn, p.key)
    on_forge = {i["id"] for i in issues}
    missing = [n for n in store.issue_ids() if n not in on_forge]
    out = {"project": p.name, "backend": p.backend, "issues": count, "pull_only": pull_only,
           "pulled": summary["pulled"], "pushed": summary["pushed"], "pending": status["pending"],
           "conflicted": status["conflicted"], "refused": summary["refused"],
           "frozen": summary["frozen"], "adopted": summary["adopted"],
           "details": summary["issues"], "commits": done["commits"]}
    if errors:
        out["push_errors"] = errors
    if missing:
        out["missing_on_forge"] = missing
    return out


def sync_status(ctx: Context, *, project=None, workspace=None) -> dict:
    """Each project's last sync outcome and its pending and conflicted counts, from the
    database alone — what the project card shows (R-ISSUE-026). No network."""
    out = []
    for p in _targets(ctx, project, workspace):
        _ensure_indexed(ctx, p)
        out.append({"project": p.name, "path": p.key, "backend": p.backend,
                    **idx.sync_status(ctx.conn, p.key)})
    return {"count": len(out), "projects": out}
