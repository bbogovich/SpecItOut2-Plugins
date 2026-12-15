"""Helpers the issue modules share: the invocation `Context`, commit-message builders, the
index refreshers and the queue lock. Split out of `api.py` so that `issue_write`, `queue_api`,
`notes` and `api` can all use them without importing one another in a circle: this module
imports none of them. Everything here is re-exported by `api`.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from . import forge as forgemod
from . import index as idx
from . import model as m
from . import project as projmod
from . import workqueue as wq
from .store import LocalStore


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Context:
    """Holds config, the index connection, and resolved projects for one invocation."""

    def __init__(self, cfg: dict, workspaces_path: Path | None = None):
        self.cfg = cfg
        self.workspaces_path = workspaces_path
        self.conn = idx.connect(cfg["issues"]["db"])
        # Workspace members whose declared forge this client does not support. Reported with
        # the result rather than skipped silently, as an unconfigured member is (R-ISSUE-022).
        self.unsupported: list[dict] = []

    def close(self):
        self.conn.close()

    def project(self, ref: str | None):
        if ref and not Path(ref).expanduser().exists():
            key = idx.project_by_name(self.conn, ref)
            if not key:
                raise m.IssueError(f"unknown project {ref!r}: pass a path, or sync it first")
            ref = key
        return projmod.resolve(ref, self.cfg, self.workspaces_path)

    def store(self, project) -> LocalStore:
        return LocalStore(project.root, project.worktree).open()


def _single_line(title: str) -> str:
    title = (title or "").strip()
    if not title:
        raise m.IssueError("a title is required")
    if "\n" in title:
        raise m.IssueError("a title must be a single line")
    return title


def _commit_msg(verb: str, n: int, actor: str, extra: str = "") -> str:
    return f"issue #{n}: {verb}{(' — ' + extra) if extra else ''}\n\nActor: {actor}"


def _note_msg(verb: str, n: int, actor: str, extra: str = "") -> str:
    return f"note #{n}: {verb}{(' — ' + extra) if extra else ''}\n\nActor: {actor}"


def _queue_msg(verb: str, actor: str, extra: str = "") -> str:
    return f"queue: {verb}{(' — ' + extra) if extra else ''}\n\nActor: {actor}"


def _check_anchor_site(p, anchor) -> None:
    """A `docs-commit` anchor comes from an implementation site, whose pages live on that
    project's `docs` branch; a specification project's site has spec versions (R-DOC-012)."""
    if anchor and m.DOCS_COMMIT in anchor and "implementation" not in p.kinds:
        raise m.IssueError(f"an anchor with {m.DOCS_COMMIT} is raised on an implementation site; "
                           f"{p.name} is {m._a(p.kind)} project, whose anchors record spec-version (R-DOC-012)")


def _promote_types(kinds) -> tuple[str, ...]:
    """What a note may become: in a specification project a spec change, on an implementation
    site a `bug` — the only implementation type a reader can raise from a page (R-DOC-010)."""
    return tuple(t for t in m.PROMOTE_TYPES if t in m.kinds_types(kinds))


def _ensure_indexed(ctx: Context, project) -> None:
    """Local projects are indexed on first read; forge projects need an explicit sync."""
    row = ctx.conn.execute("SELECT synced FROM projects WHERE key=?", (project.key,)).fetchone()
    if row is None or row["synced"] is None:
        if project.backend == "none":
            idx.reindex_project(ctx.conn, project, ctx.store(project))
        elif row is None:
            # Only when unknown: re-registering on every read of an unsynced forge project
            # would make a read write the database, and the app, which watches the database
            # for changes (R-ISSUE-023), would refresh in answer to its own reads.
            with ctx.conn:
                idx.register_project(ctx.conn, project)


def _queue_written(ctx: Context, project) -> None:
    """After a queue write: let watchers of the database know (R-ISSUE-023). Never raises —
    the commit on the branch is the mutation; this is a notification."""
    try:
        idx.touch_queue(ctx.conn, project)
    except Exception as err:   # noqa: BLE001
        import sys
        print(f"sio: could not record the queue change in the index ({err})", file=sys.stderr)


def _reindex_one(ctx: Context, project, store: LocalStore, n: int) -> None:
    """Refresh one issue in the index AFTER its change is committed to the branch.

    Never raises. The commit is the mutation; the index is a rebuildable cache. If a
    committed change were reported as a failure because the cache update failed, the
    caller would retry — and a retried create is a duplicate issue. So a failure here
    marks the project stale, and the next read reindexes it from the branch.
    """
    try:
        with ctx.conn:
            idx.register_project(ctx.conn, project)
            idx.upsert_issue(ctx.conn, project.key, store.read_issue(n), store.read_comments(n))
    except Exception as err:   # noqa: BLE001 — deliberately non-fatal, see docstring
        import sys
        print(f"sio: index update failed after commit ({err}); marked stale, next read reindexes",
              file=sys.stderr)
        try:
            with ctx.conn:
                ctx.conn.execute("UPDATE projects SET synced=NULL WHERE key=?", (project.key,))
        except Exception:   # noqa: BLE001
            pass


class _Unset:
    """Distinguishes "leave as it is" from "clear it" for optional scalar fields."""

    def __repr__(self) -> str:
        return "UNSET"


UNSET = _Unset()


def _row_summary(ctx: Context, project_key: str, n: int) -> dict:
    row = idx.issue_row(ctx.conn, project_key, n)
    if row is None:
        # Reachable after a committed write whose index update failed: report the
        # committed state rather than an error that would invite a duplicate retry.
        return {"project": project_key, "id": n, "index": "stale — run `sio issues sync --reindex`"}
    count = ctx.conn.execute("SELECT COUNT(*) FROM comments WHERE project_key=? AND issue_id=?",
                             (project_key, n)).fetchone()[0]
    return idx.summary(row, count, idx.anchor_json(ctx.conn, project_key, n))


def _comment_dict(r) -> dict:
    return {"id": r["id"], "created": r["created"], "created_by": r["created_by"],
            "modified": r["modified"], "modified_by": json.loads(r["modified_by"]), "body": r["body"]}


def _queue_entries(ctx: Context, p) -> list[dict]:
    """The project's queue entries, in order. Cheap: one file on the branch."""
    return wq.entries_of(ctx.store(p).read_queue().values)


def _queue_guard(ctx: Context, p, n: int, run: str | None, what: str) -> None:
    """R-ISSUE-017: an issue holding an active entry is locked against mutation.

    The lock is against *other runs*, not against everyone: the run that holds the entry
    is the one doing the work, and it has to be able to move the issue along. A caller
    identifies itself as that run with `--run` / SPECITOUT_RUN / X-SpecItOut-Run, the same
    way it identifies itself as an actor. Comments are never guarded (see `comment`).

    This lives in the client, not the CLI, so the HTTP API and a second app window inherit
    it unchanged — a check in the button would be no check at all.
    """
    entry = wq.active_entry(_queue_entries(ctx, p), n)
    if entry is None or (run and run == entry.get("run")):
        return
    raise m.IssueError(
        f"issue {n} cannot be {what}: it is {entry['state']} in the work queue, held by run "
        f"{entry['run']} (queued by {entry.get('queued-by')}). Comment on it instead, pass "
        f"--run {entry['run']} if you are that run, or cancel the entry with "
        f"`sio issues cancel {n}` (R-ISSUE-017)")


def _forge_label_names(p) -> list[str]:
    """Every label the SDD lifecycle needs on a forge repository: the kind's lifecycle
    labels, plus the topical vocabulary declared in sdd.json."""
    names = list(m.kinds_lifecycle(p.kinds))
    for lab in p.declared_labels():
        name = lab.get("name") if isinstance(lab, dict) else lab
        if name and name not in names:
            names.append(name)
    return names


def _require_forge_labels(p, wanted: list[str]) -> None:
    """A forge refuses labels it does not define, and the client stamps a lifecycle label
    on every new issue — so an unprovisioned repository cannot take a single issue. Say
    that, with the fix, rather than letting the forge's own error surface."""
    if p.backend == "none" or not wanted:
        return
    try:
        known = {lab["name"] for lab in forgemod.client_for(p).list_labels()}
    except m.IssueError:
        return          # a listing failure is the forge's to report, not ours to mask
    missing = [name for name in wanted if name not in known]
    if missing:
        raise m.IssueError(
            f"{p.backend} {p.owner}/{p.repo} does not define: {', '.join(missing)}. "
            "Run `sio issues labels --provision --project <path>` to create the lifecycle "
            "and topical labels this project needs.")
