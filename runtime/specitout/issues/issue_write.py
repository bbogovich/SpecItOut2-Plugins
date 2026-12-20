"""The issue write operations: create, comment, label, edit, close and reopen, with the
local-write path they share (`_mutate_local`, `_push_issue`). Re-exported by `api`; the queue
and the page notes build on them (`queue_api`, `notes`).
"""

from __future__ import annotations

import contextlib

from . import forge as forgemod
from . import index as idx
from . import migrate as migratemod
from . import model as m
from . import sync as syncmod
from . import workqueue as wq
from .design_gate import check_ready
from ._ctx import (Context,
                   UNSET,
                   _check_anchor_site,
                   _commit_msg,
                   _queue_entries,
                   _queue_guard,
                   _queue_msg,
                   _queue_written,
                   _reindex_one,
                   _require_forge_labels,
                   _row_summary,
                   _single_line,
                   now)
from .store import Doc, LocalStore, comment_filename, read_doc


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
    gate_note = check_ready(p, None, spec_refs, new=True) if start == "ready" and impl else {}   # R-ISSUE-032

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
    out = {"created": None, "commit": commit, **gate_note}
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
    gate_note = {}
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
        if set_label == "ready" and kind == "implementation" and m.lifecycle_of(labels) != "ready" \
                and not (run and run == (wq.active_entry(_queue_entries(ctx, p), n) or {}).get("run")):
            # R-ISSUE-032: not for the run holding the issue's entry (a review finishing with `ready`)
            gate_note = check_ready(p, n, cur["spec-refs"])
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
    return {**_mutate_local(ctx, p, n, actor, "labels " + ", ".join(labels), apply, after=finish,
                            fields=["labels"]), **gate_note}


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
