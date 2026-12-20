"""The work-queue operations (R-ISSUE-015..018, 029, 030). Re-exported by `api`."""

from __future__ import annotations

import json

from . import commits as commitsmod
from . import index as idx
from . import model as m
from . import workqueue as wq
from .design_gate import DesignGate
from ._ctx import (Context,
                   _ensure_indexed,
                   _queue_entries,
                   _queue_msg,
                   _queue_written,
                   now)
from .issue_write import comment, label


# ── the work queue (R-ISSUE-015..018) ───────────────────────────────────────
#
# One file, `queue.md`, on the `issues` branch, written only here and committed on every
# change — so a rebuild of the derived index cannot discard queued work, and a crash
# leaves the queue exactly as it stood. Every refusal below lives in this module rather
# than in the CLI, so the HTTP API and a second app window inherit it (R-ISSUE-016).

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
        gate, unmet = DesignGate(p), []   # R-ISSUE-032: implement only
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
            if action == "implement" and p.kind_for(row["type"]) == "implementation":
                unmet += gate.missing(n, json.loads(row["spec_refs"] or "[]"))
        gate.refuse(unmet)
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
            "entries": [wq.report(e) for e in out_entries], "commit": commit, **gate.note}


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
