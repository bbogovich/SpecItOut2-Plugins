"""Issue operations as plain functions — the single implementation behind the CLI and
the app's HTTP API (process/clients.md). Each returns a JSON-serialisable dict and
raises IssueError for anything the client refuses.

The `issues` branch is the source of truth for every project (R-ISSUE-006): writes go to it
under a lock, one commit per mutation, then the index is updated. On a forge-backed project
the write is then pushed; if the forge cannot be reached it stays on the branch, shown as
pending, and the next sync pushes it. Creating an issue is the exception: it reaches the
forge first, so the issue's id is the forge's number. Two-way sync is in `sync.py`.
"""

from __future__ import annotations

import contextlib
import json
from datetime import datetime, timezone
from pathlib import Path

from . import commits as commitsmod
from . import forge as forgemod
from . import index as idx
from . import migrate as migratemod
from . import model as m
from . import project as projmod
from . import sync as syncmod
from . import workqueue as wq
from .store import Doc, LocalStore, comment_filename, note_filename, read_doc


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


# ── helpers ─────────────────────────────────────────────────────────────────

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


def _check_topical(p, labels) -> None:
    """A local project's topical labels are the ones its sdd.json declares (R-ISSUE-010).
    A forge project's are the forge's own list, which the forge itself enforces."""
    if p.backend != "none" or not labels:
        return
    declared = [d["name"] for d in p.declared_labels()]
    bad = [lab for lab in labels if lab not in declared]
    if bad:
        have = ", ".join(declared) if declared else \
            "none — declare them in .specitout/sdd.json as labels: [{name, description}]"
        raise m.IssueError(f"label(s) {', '.join(bad)} not declared for project {p.name}; "
                           f"declared topical labels: {have} (R-ISSUE-010)")


def _feedback_applies(kind: str, actor: str, values: dict) -> bool:
    """R-ISSUE-011: a human comment on an open document-tier issue (definition, design,
    specification) is feedback."""
    current = m.lifecycle_of(values.get("labels") or [])
    return (kind in m.DOC_KINDS and not m.is_agent(actor) and values.get("state") == "open"
            and current not in m.FEEDBACK_PROTECTED and current != m.FEEDBACK_LABEL)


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


# ── reads (index only — no network) ─────────────────────────────────────────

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


# ── writes ──────────────────────────────────────────────────────────────────

def create(ctx: Context, *, project=None, title: str, issue_type: str, body: str = "",
           labels=None, spec_refs=None, spec_version=None, links=None, anchor=None, actor=None,
           priority=None, depends_on=None, milestone=None, _held_store: LocalStore | None = None) -> dict:
    """`_held_store`: a caller already holding that project's lock (note promotion)."""
    actor = m.require_actor(actor)
    title = _single_line(title)
    m.validate_type(issue_type)
    p = ctx.project(project)
    m.validate_type_for_kind(issue_type, p.kinds)
    migratemod.require_decided(ctx, p)        # a remote on a forge nobody chose: ask first, never switch
    impl = p.kind_for(issue_type) == "implementation"
    if anchor is not None:
        anchor = m.validate_anchor(anchor)
        spec_version = spec_version or anchor.get("spec-version")   # none on an implementation site
    labels = list(labels or [])
    spec_refs = [s for s in (spec_refs or []) if s]
    if m.requires_spec_refs_at_creation(issue_type, impl) and not spec_refs:
        raise m.IssueError(f"a {issue_type} issue is an implementation issue and must cite the spec "
                           "pages it concerns: pass --spec-ref (R-ISSUE-008). Only a bug may be "
                           "filed without one; the reviewer adds it during diagnosis.")
    lifecycle_given = [lab for lab in labels if lab in m.LIFECYCLE]
    if len(lifecycle_given) > 1:
        raise m.IssueError(f"one lifecycle label at most at creation, not {lifecycle_given}")
    links = m.validate_links(links)
    _check_anchor_site(p, anchor)
    start = m.starting_label(actor, issue_type, p.kind_for(issue_type), links)
    if lifecycle_given and lifecycle_given[0] != start:
        # Filed already complete (an agent's well-defined issue at `ready`): the move from the starting label,
        # made at creation, under the same rules as `issues label --set`. It saves a review pass that has
        # nothing left to decide.
        want = lifecycle_given[0]
        try:
            m.validate_lifecycle_for_kind(want, p.kind_for(issue_type))
            m.check_lifecycle_transition(start, want, actor, p.kind_for(issue_type), links)
        except m.IssueError as err:
            raise m.IssueError(f"{want!r} cannot be set at creation: {err}. The client chooses the starting label "
                               f"from the actor ({start!r} here); an agent may file a complete issue at 'ready'") from None
        if want == "ready" and not body.strip():
            raise m.IssueError("'ready' at creation needs a well-defined issue: give it a body (what to do, "
                               "and how to tell it is done)")
        start = want
    labels = [start] + [lab for lab in labels if lab not in m.LIFECYCLE]
    _check_topical(p, m.topical(labels))
    priority = m.validate_priority(priority)
    depends_on = m.validate_depends_on(depends_on, project_name=p.name)

    forge = p.backend != "none"
    if forge:
        # Creation reaches the forge first, so the id is the forge's number (R-ISSUE-006). Only
        # the fields set once at creation go in the body's hidden block; the rest follow in a
        # metadata comment, pushed like any other write (R-ISSUE-024).
        client = forgemod.client_for(p)
        _require_forge_labels(p, labels)
        n_forge = client.create_issue(title, body, labels, {"type": issue_type, "actor": actor,
                                                            **({"anchor": anchor} if anchor else {})})

    store = _held_store or ctx.store(p)
    with (contextlib.nullcontext() if _held_store else store.locked()):
        ids = store.issue_ids()
        n = n_forge if forge else ((ids[-1] + 1) if ids else 1)
        ts = now()
        values = {
            "id": n, "title": title, "type": issue_type, "state": "open", "state-reason": None,
            "labels": labels, "assignees": [], "milestone": milestone or None, "locked": False,
            "priority": priority, "depends-on": depends_on,
            "spec-version": spec_version, "spec-refs": spec_refs, "links": links or [],
            "created": ts, "created-by": actor, "modified": ts, "modified-by": [actor],
            "closed": None, "closed-by": None,
        }
        if anchor:   # only issues raised from the documentation view carry one
            values["anchor"] = anchor
        doc = Doc(values=values, body=body)
        if forge:
            values.update({"forge": p.backend, "forge-number": n})
            # What the forge now holds: everything but the metadata fields, which it has yet
            # to receive. They are pending until the metadata comment is pushed.
            values["baseline"] = {**syncmod.baseline_of(syncmod.local_values(doc)),
                                  **{f: syncmod.norm(f, None) for f in syncmod.META_FIELDS}}
            syncmod.mark_written(store, n, doc, ())
        commit = store.write_issue(doc, _commit_msg("created", n, actor, title))
        _reindex_one(ctx, p, store, n)
    out = {"created": None, "commit": commit}
    if forge:
        out["sync"] = _push_issue(ctx, p, n)
    out["created"] = _row_summary(ctx, p.key, n)
    return out


def comment(ctx: Context, *, project=None, n: int, body: str, actor=None,
            _feedback: bool = True) -> dict:
    """`_feedback=False`: a comment the client posts on its own account — the cancellation
    note — which R-ISSUE-017 says MUST NOT move the lifecycle label (R-ISSUE-011 is for a
    person steering the issue, not for a record of a queue release)."""
    actor = m.require_actor(actor)
    if not (body or "").strip():
        raise m.IssueError("a comment body is required")
    p = ctx.project(project)
    p.kinds         # decides R-ISSUE-011 below; checked before anything is written
    store = ctx.store(p)
    feedback = None
    with store.locked():
        issue = store.read_issue(n)   # must exist
        kind = p.kind_for(issue.values.get("type"))
        existing = store.comment_numbers(n)
        c = (existing[-1] + 1) if existing else 1
        ts = now()
        values = {"issue": n, "id": c, "created": ts, "created-by": actor, "modified": ts,
                  "modified-by": [actor]}
        # A new comment is a new file: it cannot touch an existing one, which is what
        # makes the thread additive by construction rather than by discipline.
        commit = store.write_comment(Doc(values=values, body=body), _commit_msg(f"comment {c}", n, actor), new=True)
        # R-ISSUE-011: the label change is its own mutation, so its own commit — the branch
        # log then shows the comment and the state change it caused as two separate events.
        if _feedback and _feedback_applies(kind, actor, issue.values):
            before = m.lifecycle_of(issue.values.get("labels") or [])
            syncmod.prepare_write(issue)
            issue.values["labels"] = [m.FEEDBACK_LABEL] + m.topical(issue.values.get("labels"))
            issue.values["modified"] = now()
            issue.values["modified-by"] = m.merge_actor(issue.values.get("modified-by"), actor)
            syncmod.mark_written(store, n, issue, ["labels"])
            fcommit = store.write_issue(issue, _commit_msg(
                f"labels {', '.join(issue.values['labels'])}", n, actor,
                f"automatic: human feedback in comment {c} (R-ISSUE-011)"))
            feedback = {"from": before, "to": m.FEEDBACK_LABEL, "commit": fcommit}
        _reindex_one(ctx, p, store, n)
    out = {"issue": n, "comment": c, "file": comment_filename(n, c), "commit": commit}
    if feedback:
        out["lifecycle_changed"] = feedback
    if p.backend != "none":
        out["sync"] = _push_issue(ctx, p, n)
        # The push may have renumbered the comment after forge comments it had not seen.
        out["comment"] = _comment_number_after_push(ctx, p, n, c, out["sync"])
        out["file"] = comment_filename(n, out["comment"])
        out["comments"] = _row_summary(ctx, p.key, n)["comments"]
    return out


def _mutate_local(ctx: Context, p, n: int, actor: str, verb: str, fn, after=None,
                  fields=()) -> dict:
    """`after(store)`, if given, runs under the same lock once the issue is written, and its
    result (when not None) is reported as `queue_finished` — the outcome write (R-ISSUE-018).

    `fields`: the synchronised fields this write sets. On a forge-backed project they are
    recorded as pending and pushed once the commit is made; a push that fails leaves them
    pending, and the write has still succeeded (R-ISSUE-006)."""
    store = ctx.store(p)
    with store.locked():
        doc = store.read_issue(n)
        syncmod.prepare_write(doc)
        fn(doc.values, doc)
        doc.values["modified"] = now()
        doc.values["modified-by"] = m.merge_actor(doc.values.get("modified-by"), actor)
        syncmod.mark_written(store, n, doc, fields)
        commit = store.write_issue(doc, _commit_msg(verb, n, actor))
        _reindex_one(ctx, p, store, n)
        finished = after(store) if after else None
    pushed = _push_issue(ctx, p, n) if p.backend != "none" else None
    out = _row_summary(ctx, p.key, n)
    out["commit"] = commit
    if pushed is not None:
        out["sync"] = pushed
    if finished is not None:
        out["queue_finished"] = finished
    return out


def _push_issue(ctx: Context, p, n: int) -> dict:
    """Push one issue straight after a client write on a forge-backed project.

    Never raises: the write is already committed on the branch, which is the record. A forge
    that cannot be reached, or a sync already running, leaves the write pending, and the next
    sync pushes it (R-ISSUE-006). The issue is fully reconciled on the way — forge changes
    made since the last sync are compared, not overwritten."""
    store = ctx.store(p)
    try:
        with syncmod.sync_lock(store, timeout=5.0):
            client = forgemod.client_for(p)
            fi = client.normalise_issue(client.get_issue(n))
            out = syncmod.sync_issues(store, p, client, [fi], pull_only=False)
    except m.IssueError as err:
        return {"pushed": False, "pending": True, "error": str(err)}
    finally:
        _reindex_one(ctx, p, store, n)
    try:
        idx.set_forge_seen(ctx.conn, p.key, {n: None})
    except Exception:   # noqa: BLE001 — a cache; the next sync compares in full regardless
        pass
    report = out["reports"].get(n)
    result = report.as_dict() if report else {"id": n}
    result["pushed"] = not (report and report.error)
    if report and report.error:
        result["pending"] = True
    return result


def _comment_number_after_push(ctx: Context, p, n: int, c: int, pushed: dict) -> int:
    for move in pushed.get("renumbered") or []:
        if move.get("from") == c:
            return int(move["to"])
    return c


def _finish_on_outcome(store: LocalStore, n: int, run, label, actor: str) -> dict | None:
    """R-ISSUE-018: when the run holding an issue's active entry sets one of that action's
    outcome labels, the entry is finished `done` in the same write — under the lock the
    label was written in, so no reader sees the label without the finish. Without this a
    session could record its outcome and stop, leaving the queue saying the work was still
    held (SpecItOut#64). Caller holds `store.locked()`. Returns the finished entry, or None."""
    if not (run and label):
        return None
    doc = store.read_queue()
    entries = wq.entries_of(doc.values)
    entry = wq.active_entry(entries, n)
    if entry is None or entry.get("run") != run or not wq.is_outcome(entry.get("action"), label):
        return None
    entry["state"] = "done"
    entry["finished"] = now()
    doc.values["entries"] = entries
    commit = store.write_queue(doc, _queue_msg(f"issue {n} done", actor,
                                               f"run {run}, outcome `{label}` (R-ISSUE-018)"))
    out = wq.report(entry)
    out["commit"] = commit
    return out


def _current(ctx: Context, p, n: int) -> dict:
    """Current type and labels, from the branch — authoritative for every backend (R-ISSUE-006)."""
    store = ctx.store(p)
    v = store.read_issue(n).values
    return {"type": v.get("type"), "labels": list(v.get("labels") or []),
            "spec-refs": list(v.get("spec-refs") or []), "links": list(v.get("links") or []),
            "comments": len(store.comment_numbers(n))}


def label(ctx: Context, *, project=None, n: int, set_label=None, add=None, remove=None, actor=None,
          run=None) -> dict:
    actor = m.require_actor(actor)
    add, remove = list(add or []), list(remove or [])
    if not (set_label or add or remove):
        raise m.IssueError("nothing to do: pass --set, --add or --remove")
    for lab in add + remove:
        if lab in m.LIFECYCLE:
            raise m.IssueError(f"{lab!r} is a lifecycle label: use --set, which replaces the current one")
    p = ctx.project(project)
    _queue_guard(ctx, p, n, run, "relabelled")
    if set_label:
        m.validate_lifecycle_for_kind(set_label, p.kinds)
    cur = _current(ctx, p, n)
    kind = p.kind_for(cur["type"])
    labels = cur["labels"]
    _check_topical(p, [lab for lab in add if lab not in labels])
    if set_label:
        m.validate_lifecycle_for_type(set_label, cur["type"] or "", kind == "implementation")
        m.check_lifecycle_transition(m.lifecycle_of(labels), set_label, actor, kind, cur["links"])
        if cur["type"] == "bug" and set_label in m.BUG_POST_DIAGNOSIS:
            if not cur["spec-refs"]:
                raise m.IssueError(f"bug #{n} cannot move to {set_label!r}: it has no spec references. "
                                   "Diagnosis must identify the requirement it violates — add it with "
                                   "`sio issues edit <id> --spec-ref PAGE` (R-ISSUE-008)")
            if cur["comments"] < 1:
                raise m.IssueError(f"bug #{n} cannot move to {set_label!r}: there is no analysis comment. "
                                   "Record the cause, the spec pages involved and the proposed fix "
                                   "with `sio issues comment` first (R-ISSUE-008)")
        labels = [set_label] + m.topical(labels)
    labels = [lab for lab in labels if lab not in remove] + [lab for lab in add if lab not in labels]
    # A forge refuses a label it does not define; say so now rather than leave the write
    # pending behind a push that can never succeed (R-ISSUE-010).
    _require_forge_labels(p, [lab for lab in labels if lab not in cur["labels"]])

    def finish(store):
        finished = _finish_on_outcome(store, n, run, set_label, actor)
        if finished is not None:
            _queue_written(ctx, p)
        return finished

    def apply(values, _doc):
        values["labels"] = labels
    return _mutate_local(ctx, p, n, actor, "labels " + ", ".join(labels), apply, after=finish,
                         fields=["labels"])


def edit(ctx: Context, *, project=None, n: int, title=None, assignees=None, milestone=None,
         body=None, spec_refs=None, spec_version=None, priority=UNSET, depends_on=None,
         actor=None, run=None) -> dict:
    actor = m.require_actor(actor)
    if body is not None and m.is_agent(actor):
        raise m.IssueError("agents may not rewrite an issue body: it is the issue as originally "
                           "reported. Add a comment instead (app/formats/local-issue-format.md)")
    if all(x is None for x in (title, assignees, milestone, body, spec_refs, spec_version,
                               depends_on)) and priority is UNSET:
        raise m.IssueError("nothing to edit")
    if priority is not UNSET:
        priority = m.validate_priority(priority)
    if spec_refs is not None:
        spec_refs = [r for r in spec_refs if r]
    title = _single_line(title) if title is not None else None
    p = ctx.project(project)
    _queue_guard(ctx, p, n, run, "edited")
    fields = [f for f, v in (("title", title), ("assignees", assignees), ("body", body),
                             ("spec-refs", spec_refs), ("spec-version", spec_version),
                             ("depends-on", depends_on)) if v is not None]
    if priority is not UNSET:
        fields.append("priority")

    def apply(values, doc):
        if title is not None:
            values["title"] = title
        if assignees is not None:
            values["assignees"] = list(assignees)
        if milestone is not None:
            values["milestone"] = milestone or None
        if body is not None:
            doc.body = body
        if spec_refs is not None:
            values["spec-refs"] = spec_refs
        if spec_version is not None:
            values["spec-version"] = spec_version
        if priority is not UNSET:
            values["priority"] = priority
        if depends_on is not None:
            values["depends-on"] = m.validate_depends_on(depends_on, project_name=p.name, self_id=n)
    return _mutate_local(ctx, p, n, actor, "edited", apply, fields=fields)


def edit_comment(ctx: Context, *, project=None, n: int, c: int, body: str, actor=None) -> dict:
    actor = m.require_actor(actor)
    if m.is_agent(actor):
        raise m.IssueError("agents never edit existing comments: corrections go in a following "
                           "comment, so the thread never contradicts itself")
    p = ctx.project(project)
    if p.backend != "none":
        raise m.IssueError(f"a comment on a {p.backend}-backed project is edited on {p.backend}; the next "
                           "sync brings the edit into the issues branch")
    store = ctx.store(p)
    with store.locked():
        path = store.comment_path(n, c)
        if not path.exists():
            raise m.IssueError(f"comment {c} on issue {n} does not exist")
        doc = read_doc(path)
        doc.body = body
        doc.values["modified"] = now()
        doc.values["modified-by"] = m.merge_actor(doc.values.get("modified-by"), actor)
        commit = store.write_comment(doc, _commit_msg(f"comment {c} edited", n, actor), new=False)
        _reindex_one(ctx, p, store, n)
    return {"issue": n, "comment": c, "commit": commit}


def close(ctx: Context, *, project=None, n: int, reason: str, actor=None, run=None) -> dict:
    actor = m.require_actor(actor)
    if reason not in m.CLOSE_REASONS:
        raise m.IssueError(f"reason must be one of {', '.join(m.CLOSE_REASONS)}")
    p = ctx.project(project)
    _queue_guard(ctx, p, n, run, "closed")

    def apply(values, _doc):
        # Closing a closed issue again is how a state-reason conflict is settled: an ordinary
        # write of the chosen value (R-ISSUE-025). `state` itself has two values, so both
        # sides changing it means they agree; its reason is what can differ.
        if values.get("state") == "closed" and not _state_conflicted(values):
            raise m.IssueError(f"issue {n} is already closed")
        ts = now()
        values.update({"state": "closed", "state-reason": reason, "closed": ts, "closed-by": actor})
    return _mutate_local(ctx, p, n, actor, f"closed ({reason})", apply, fields=["state", "state-reason"])


def _state_conflicted(values: dict) -> bool:
    return bool({"state", "state-reason"} & set(values.get("conflicts") or {}))


def reopen(ctx: Context, *, project=None, n: int, actor=None, run=None) -> dict:
    actor = m.require_actor(actor)
    p = ctx.project(project)
    _queue_guard(ctx, p, n, run, "reopened")

    def apply(values, _doc):
        if values.get("state") != "closed" and not _state_conflicted(values):
            raise m.IssueError(f"issue {n} is not closed")
        values.update({"state": "open", "state-reason": "reopened", "closed": None, "closed-by": None})
    return _mutate_local(ctx, p, n, actor, "reopened", apply, fields=["state", "state-reason"])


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


# ── the work queue (R-ISSUE-015..018) ───────────────────────────────────────
#
# One file, `queue.md`, on the `issues` branch, written only here and committed on every
# change — so a rebuild of the derived index cannot discard queued work, and a crash
# leaves the queue exactly as it stood. Every refusal below lives in this module rather
# than in the CLI, so the HTTP API and a second app window inherit it (R-ISSUE-016).

def _queue_msg(verb: str, actor: str, extra: str = "") -> str:
    return f"queue: {verb}{(' — ' + extra) if extra else ''}\n\nActor: {actor}"


def queue(ctx: Context, *, project=None, state=None) -> dict:
    """The queue in order, history included. `state` filters; `active` means waiting or
    in-progress. `stale` is derived on every read, never stored (R-ISSUE-018)."""
    want = wq.validate_filter(state)
    p = ctx.project(project)
    settled = _settle(ctx, p)
    entries = _queue_entries(ctx, p)
    if want == "active":
        entries = [e for e in entries if e.get("state") in wq.ACTIVE]
    elif want is not None:
        entries = [e for e in entries if e.get("state") == want]
    items = [wq.report(e) for e in entries]
    out = {"project": p.name, "count": len(items),
           "active": sum(1 for i in items if i["active"]),
           "stale": sum(1 for i in items if i["stale"]), "entries": items}
    if settled:
        out["settled"] = settled
    return out


def queue_check(ctx: Context, *, project=None, indicator=None) -> dict:
    """Flag every open implementation issue whose lifecycle label contradicts its commit
    indicator (R-ISSUE-029). A read: it reports, and never changes a label.

    Every open implementation issue is returned with its indicator, so a queue view can filter
    on it; `indicator` narrows `issues` to with-commits, without-commits or contradicting."""
    if indicator is not None and indicator not in commitsmod.FILTERS:
        raise m.IssueError(f"unknown indicator filter {indicator!r}; expected one of "
                           f"{', '.join(commitsmod.FILTERS)}")
    p = ctx.project(project)
    if "implementation" not in p.kinds:
        return {"project": p.name, "kind": p.kind, "checked": 0, "flagged": [], "issues": [],
                "note": "a specification project has no implementation issues to check"}
    _ensure_indexed(ctx, p)
    history = commitsmod.History(p.root, p.name)   # one git log for every issue checked
    rows = ctx.conn.execute("SELECT * FROM issues WHERE project_key=? AND state='open' ORDER BY id",
                            (p.key,)).fetchall()
    issues, flagged, checked = [], [], 0
    for row in rows:
        if not m.is_impl_issue(p.kinds, row["type"] or ""):
            continue
        checked += 1
        ind = history.indicator(row["id"], json.loads(row["links"]))
        thread = [r["body"] for r in idx.comment_rows(ctx.conn, p.key, row["id"])]
        reason = commitsmod.contradiction(row["lifecycle"], ind, thread)
        item = {"id": row["id"], "title": row["title"], "lifecycle": row["lifecycle"],
                "commit_indicator": {k: ind[k] for k in ("count", "newest", "text")},
                "contradiction": reason}
        if reason:
            flagged.append(item)
        if indicator is None or commitsmod.matches_filter(indicator, ind, reason):
            issues.append(item)
    return {"project": p.name, "checked": checked, "count": len(flagged), "flagged": flagged,
            **({"filter": indicator} if indicator else {}), "issues": issues}


SETTLE_ACTOR = "agent:sio"


def _settle(ctx: Context, p) -> list[dict]:
    """Settle `done` every active entry whose run has gone but whose issue already carries the
    action's outcome label, or a later one: the action completed without the finish being
    recorded (R-ISSUE-018). A comment on each names the label as the evidence.

    Done on a read because no write is coming: the run that should have finished is gone.
    Only a run known to be gone qualifies — liveness unknown is never treated as dead — and a
    process ending is never itself evidence. Never fails the read it runs in.
    """
    try:
        candidates = [e for e in _queue_entries(ctx, p) if wq.is_stale(e) is True]
        if not candidates:
            return []
        _ensure_indexed(ctx, p)
        evidence = {}
        for e in candidates:
            row = idx.issue_row(ctx.conn, p.key, e.get("issue"))
            if row is not None and wq.completed_by(e, row["lifecycle"], row["modified"]):
                evidence[wq._seq(e)] = row["lifecycle"]
        if not evidence:
            return []
        store = ctx.store(p)
        with store.locked():
            doc = store.read_queue()
            entries = wq.entries_of(doc.values)
            done = [e for e in entries if wq._seq(e) in evidence and wq.is_stale(e) is True]
            if not done:
                return []
            ts = now()
            for e in done:
                e["state"], e["finished"] = "done", ts
            doc.values["entries"] = entries
            store.write_queue(doc, _queue_msg(
                f"settled {len(done)} {'entry' if len(done) == 1 else 'entries'} done on read",
                SETTLE_ACTOR, "run gone, outcome label present (R-ISSUE-018)"))
        _queue_written(ctx, p)
    except m.IssueError as err:
        import sys
        print(f"sio: could not settle finished queue entries ({err}); they are reported as they stand",
              file=sys.stderr)
        return []
    out = []
    for e in done:
        lab = evidence[wq._seq(e)]
        body = (f"Queue entry {e['seq']} ({e['action']}, run {e['run']}) was settled done on read: its run "
                f"has gone, and the issue carries `{lab}`, "
                + ("an outcome" if wq.is_outcome(e["action"], lab) else "a label past the outcome")
                + f" of {e['action']} — evidence the action completed without its finish being "
                "recorded (R-ISSUE-018).")
        item = {**wq.report(e), "evidence": lab}
        try:
            item["comment"] = comment(ctx, project=p.key, n=e["issue"], body=body,
                                      actor=SETTLE_ACTOR).get("comment")
        except m.IssueError as err:   # the settlement is committed; say so rather than hide it
            item["comment_error"] = str(err)
        out.append(item)
    return out


def enqueue(ctx: Context, *, project=None, ids, action: str, actor=None, run=None,
            plan: bool = False) -> dict:
    """Append one entry per issue, in the order given, sharing one run (R-ISSUE-015).

    All or nothing: every issue is checked before any entry is written, so a batch that
    one issue blocks claims none of the others (R-ISSUE-016). A partially queued batch is
    the worst outcome available — some issues claimed, the rest still free for a second run.

    `plan`: append `planned` entries with no run, handed to nobody (R-ISSUE-030). Without it,
    an issue whose planned entry is for this same action has that entry started — given the
    run and set `waiting` in place — rather than a second one appended; a planned entry for a
    different action refuses the trigger, as an active one does.
    """
    actor = m.require_actor(actor)
    action = wq.validate_action(action)
    if plan and run:
        raise m.IssueError("a planned entry has no run until it is started (R-ISSUE-030): "
                           "--plan takes no --run")
    ids = [int(i) for i in (ids or [])]
    if not ids:
        raise m.IssueError("enqueue needs at least one issue id")
    seen = [i for i in ids if ids.count(i) > 1]
    if seen:
        raise m.IssueError(f"issue {seen[0]} appears twice in this batch: an issue can hold only "
                           "one active queue entry (R-ISSUE-016)")
    p = ctx.project(project)
    _ensure_indexed(ctx, p)
    store = ctx.store(p)
    with store.locked():
        doc = store.read_queue()
        entries = wq.entries_of(doc.values)
        starting = {}   # issue -> its planned entry, started in place by this trigger
        for n in ids:
            row = idx.issue_row(ctx.conn, p.key, n)
            if row is None:
                raise m.IssueError(f"issue {n} does not exist")
            held = wq.held_entry(entries, n)
            if held is not None and not plan and held["state"] == "planned" \
                    and held.get("action") == action:
                starting[n] = held
            elif held is not None:
                raise m.IssueError(
                    f"issue {n} is already {held['state']} in the work queue, {wq.holder(held)} "
                    f"(queued by {held.get('queued-by')}); "
                    f"{'no issue in this batch was queued' if len(ids) > 1 else 'nothing was queued'} "
                    "(R-ISSUE-016)")
            wq.check_action_allowed(action, n, row["lifecycle"], row["state"], row["type"])
        ts = now()
        # A run minted here belongs to no process that outlives the work: the CLI exits as
        # soon as it returns, and the HTTP server is not the session that does the work. So
        # it names no owner, and reads as liveness unknown rather than stale (R-ISSUE-018).
        # A long-lived owner — the app, or a session — mints its own and passes it as `run`.
        run = None if plan else (run or wq.unowned_run_id(ts))
        seq = wq.next_seq(entries)
        added, out_entries = [], []
        for n in ids:
            if n in starting:
                entry = starting[n]
                entry["state"], entry["run"] = "waiting", run
            else:
                entry = wq.new_entry(seq=seq, issue=n, action=action, run=run, queued=ts,
                                     actor=actor, state="planned" if plan else "waiting")
                seq += 1
                added.append(entry)
            out_entries.append(entry)
        doc.values["entries"] = entries + added
        verb = "planned" if plan else "queued"
        commit = store.write_queue(doc, _queue_msg(
            f"{action} {verb} for issue(s) {', '.join(str(i) for i in ids)}", actor,
            "no run" if plan else f"run {run}"))
    _queue_written(ctx, p)
    return {"run": run, "action": action, "count": len(out_entries),
            "entries": [wq.report(e) for e in out_entries], "commit": commit}


def dispatch(ctx: Context, *, project=None, ids=None, runs=None, actor=None) -> dict:
    """Start planned entries — the named ones, or all of them — in one write (R-ISSUE-030).

    Each entry is re-checked against R-ISSUE-016's gate for its issue's current state: a plan
    locks nothing, so the issue may have moved since it was added. An entry that fails stays
    `planned` and is reported with the reason, and so is any entry being started here that
    depends on a skipped one — running it without its dependency is the mistake `depends-on`
    records. The rest are ordered by the order they were added, moved only where a
    `depends-on` between two of them requires, and given one run per role session
    (`runs`, assigned in the order the roles first appear; a run is minted for any role left
    without one) and set `waiting`. `seq` is not renumbered — it is assigned once — so the
    order each role's run is to work in is reported as `order`.
    """
    actor = m.require_actor(actor)
    runs = [r for r in (runs or []) if (r or "").strip()]
    p = ctx.project(project)
    _ensure_indexed(ctx, p)
    store = ctx.store(p)
    with store.locked():
        doc = store.read_queue()
        entries = wq.entries_of(doc.values)
        planned = [e for e in entries if e.get("state") == "planned"]
        if ids:
            want = [int(i) for i in ids]
            for n in want:
                if not any(e.get("issue") == n for e in planned):
                    raise m.IssueError(f"issue {n} has no planned queue entry to start; nothing was started")
            planned = [e for e in planned if e.get("issue") in want]
        depends, skipped = {}, {}
        for e in planned:
            n = e.get("issue")
            row = idx.issue_row(ctx.conn, p.key, n)
            if row is None:
                skipped[n] = f"issue {n} does not exist"
                continue
            depends[n] = {int(ref.split("#", 1)[1]) for ref in json.loads(row["depends_on"] or "[]")
                          if ref.split("#", 1)[0] == p.name}
            try:
                wq.check_action_allowed(e.get("action"), n, row["lifecycle"], row["state"], row["type"])
            except m.IssueError as err:
                skipped[n] = str(err)
        ordered = wq.dependency_order(planned, depends)
        for e in ordered:   # dependents of a skipped entry, transitively: order puts them after it
            n = e.get("issue")
            blocker = next((d for d in sorted(depends.get(n, ())) if d in skipped), None)
            if n not in skipped and blocker is not None:
                skipped[n] = (f"issue {n} depends on #{blocker}, whose planned entry is not being "
                              "started (R-ISSUE-030)")
        started = [e for e in ordered if e.get("issue") not in skipped]
        roles = []
        for e in started:
            role = wq.ACTION_ROLE[e.get("action")]
            if role not in roles:
                roles.append(role)
        if runs and len(runs) < len(roles):
            raise m.IssueError(f"these entries need one run per role ({', '.join(roles)}): "
                               f"{len(runs)} given; nothing was started")
        ts = now()
        run_of = {role: (runs[i] if i < len(runs) else wq.unowned_run_id(ts))
                  for i, role in enumerate(roles)}
        for e in started:
            e["state"], e["run"] = "waiting", run_of[wq.ACTION_ROLE[e.get("action")]]
        commit = None
        if started:
            doc.values["entries"] = entries
            commit = store.write_queue(doc, _queue_msg(
                f"started planned issue(s) {', '.join(str(e['issue']) for e in started)}", actor,
                ", ".join(f"{role} run {run_of[role]}" for role in roles)))
    if started:
        _queue_written(ctx, p)
    order = {e.get("issue"): i for i, e in enumerate(started)}
    return {"project": p.name,
            "runs": [{"role": role, "run": run_of[role],
                      "order": [e["issue"] for e in started if wq.ACTION_ROLE[e["action"]] == role]}
                     for role in roles],
            "started": [{**wq.report(e), "order": order[e["issue"]]} for e in started],
            "skipped": [{**wq.report(e), "reason": skipped[e["issue"]]} for e in ordered
                        if e.get("issue") in skipped],
            "commit": commit}


def _move_entry(ctx: Context, p, n: int, run: str, actor: str, from_states, to_state: str,
                stamp: str | None, verb: str, already=()) -> dict:
    """`already`: states in which the move has in effect been made, so repeating it is a
    no-op that reports the entry rather than an error (finishing twice, R-ISSUE-018)."""
    store = ctx.store(p)
    with store.locked():
        doc = store.read_queue()
        entries = wq.entries_of(doc.values)
        mine = [e for e in entries if e.get("issue") == n and e.get("run") == run]
        entry = next((e for e in mine if e.get("state") in from_states), None)
        if entry is None:
            if not mine:
                raise m.IssueError(f"run {run} holds no queue entry for issue {n}")
            if mine[-1].get("state") in already:
                out = wq.report(mine[-1])
                out["already"] = True
                return out
            raise m.IssueError(
                f"run {run}'s entry for issue {n} is {mine[-1]['state']}, not "
                f"{' or '.join(from_states)}")
        entry["state"] = to_state
        if stamp:
            entry[stamp] = now()
        doc.values["entries"] = entries
        commit = store.write_queue(doc, _queue_msg(f"issue {n} {verb}", actor, f"run {run}"))
    _queue_written(ctx, p)
    out = wq.report(entry)
    out["commit"] = commit
    return out


def queue_start(ctx: Context, *, project=None, n: int, run: str, actor=None) -> dict:
    """A run marks its entry in-progress as it begins that issue (R-ISSUE-018)."""
    actor = m.require_actor(actor)
    if not (run or "").strip():
        raise m.IssueError("start needs the run that owns the entry: pass --run")
    p = ctx.project(project)
    return _move_entry(ctx, p, n, run, actor, ("waiting",), "in-progress", "started", "started")


def queue_finish(ctx: Context, *, project=None, n: int, run: str, result: str, actor=None,
                 outcome: str | None = None) -> dict:
    """A run leaves its entry `done` or `failed` when that issue is finished. The entry is
    retained as history and does not block the issue being queued again (R-ISSUE-018).

    `outcome` sets that outcome label and finishes the entry `done` atomically — the
    closing step of every queue skill. Finishing an entry already finished is a no-op."""
    actor = m.require_actor(actor)
    if not (run or "").strip():
        raise m.IssueError("finish needs the run that owns the entry: pass --run")
    result = wq.validate_result(result)
    if outcome is not None and result != "done":
        raise m.IssueError("--outcome records a completed action, so it finishes the entry done; "
                           "a failed action is `finish --result failed` with a comment (R-ISSUE-018)")
    p = ctx.project(project)
    if outcome:
        if result != "done":
            raise m.IssueError("--outcome records a completed action: use it with --result done "
                               "(a failed action is `--result failed` with a comment, R-ISSUE-018)")
        entry = wq.active_entry(_queue_entries(ctx, p), n)
        if entry is None or entry.get("run") != run:
            raise m.IssueError(f"run {run} holds no active queue entry for issue {n}")
        if not wq.is_outcome(entry.get("action"), outcome):
            wanted = ", ".join(f"`{lab}`" for lab in wq.ACTION_OUTCOMES.get(entry.get("action"), ()))
            raise m.IssueError(f"{outcome!r} is not an outcome of {entry.get('action')}; expected one of "
                               f"{wanted} (R-ISSUE-018)")
        labelled = label(ctx, project=p.key, n=n, set_label=outcome, actor=actor, run=run)
        finished = labelled.get("queue_finished")
        if finished is None:   # someone else's write got there first; settle it explicitly
            finished = _move_entry(ctx, p, n, run, actor, wq.ACTIVE, "done", "finished", "done",
                                   already=("done",))
        finished["outcome"] = outcome
        return finished
    return _move_entry(ctx, p, n, run, actor, ("in-progress",), result, "finished", result,
                       already=(result,))


def cancel(ctx: Context, *, project=None, n: int | None = None, run: str | None = None,
           actor=None, reason: str | None = None) -> dict:
    """Cancel one issue's active entry, or every active entry of a run (R-ISSUE-017).

    Two steps, deliberately in this order: the queue is written and committed first, which
    releases the issues, and only then is the cancellation recorded as a comment on each.
    A comment is a separate mutation under the same lock, and the lock is not re-entrant —
    so the release is what must not be lost if the comments fail half way.
    """
    actor = m.require_actor(actor)
    if (n is None) == (run is None):
        raise m.IssueError("cancel takes either an issue id or --run, not both and not neither")
    p = ctx.project(project)
    store = ctx.store(p)
    with store.locked():
        doc = store.read_queue()
        entries = wq.entries_of(doc.values)
        if n is not None:
            held = wq.held_entry(entries, n)
            if held is None:
                raise m.IssueError(f"issue {n} holds no active or planned queue entry; nothing to cancel")
            targets = [held]
        else:
            targets = [e for e in entries if e.get("run") == run and e.get("state") in wq.ACTIVE]
            if not targets:
                raise m.IssueError(f"run {run} holds no active queue entry; nothing to cancel")
        ts = now()
        for entry in targets:
            entry["state"] = "cancelled"
            entry["finished"] = ts
        doc.values["entries"] = entries
        what = f"issue {n}" if n is not None else f"run {run}"
        many = "entry" if len(targets) == 1 else "entries"
        commit = store.write_queue(doc, _queue_msg(f"cancelled {what}", actor,
                                                   f"{len(targets)} {many}"))
    _queue_written(ctx, p)
    # R-ISSUE-017: the cancellation is recorded as a comment on each affected issue — except a
    # planned entry's removal, which released nothing and is not commented on (R-ISSUE-030).
    comments, failed = [], []
    for entry in (t for t in targets if t.get("run")):
        note = (f"Queue entry {entry['seq']} ({entry['action']}, run {entry['run']}) was cancelled by "
                f"{actor}." + (f"\n\n{reason.strip()}" if (reason or "").strip() else ""))
        try:
            # Never feedback: a cancellation is a queue record, not the developer steering
            # the issue, and R-ISSUE-017 forbids it moving the lifecycle label.
            comments.append(comment(ctx, project=p.key, n=entry["issue"], body=note, actor=actor,
                                    _feedback=False))
        except m.IssueError as err:   # the release already happened; say so rather than hide it
            failed.append({"issue": entry["issue"], "error": str(err)})
    out = {"cancelled": [wq.report(e) for e in targets], "count": len(targets),
           "comments": [c.get("comment") for c in comments], "commit": commit}
    if failed:
        out["comment_failures"] = failed
    return out


def resume(ctx: Context, *, project=None) -> dict:
    """Report where a resumed queue continues: the first unfinished entry, in order.

    A read, not a write — resuming is the run's job, and telling it where to start is this
    client's. `stale` says whether the run that held the entry is still alive (R-ISSUE-018).
    """
    p = ctx.project(project)
    settled = _settle(ctx, p)
    entries = _queue_entries(ctx, p)
    pending = [e for e in entries if e.get("state") in wq.ACTIVE]
    first = wq.first_unfinished(entries)
    out = {"project": p.name, "resume_at": wq.report(first) if first else None,
           "remaining": [wq.report(e) for e in pending],
           "stale": [wq.report(e) for e in pending if wq.is_stale(e)]}
    if settled:
        out["settled"] = settled
    return out


# ── sync ────────────────────────────────────────────────────────────────────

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

