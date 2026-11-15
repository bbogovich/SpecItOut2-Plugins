"""The project's work queue (R-ISSUE-015..018) — vocabulary, derived state, run identity.

This module is pure logic over a list of entry dicts. The file it describes, `queue.md`,
lives on the `issues` branch and is read and written by `store.LocalStore`; the operations
that mutate it live in `api`. Keeping the rules here means the CLI, the HTTP API and the
app all get the same answers, which is the point of R-ISSUE-016.

Two things are **derived, never stored**:

*An issue's queue state* is the state of its one active entry, or `None`. Nothing is
written onto the issue, so the issue and the queue cannot disagree (R-ISSUE-015).

*Staleness* is "the run that owns this entry is no longer alive". Nothing is written when
a run crashes — a crash gets no chance to write anything — so liveness has to be readable
from what was already recorded. The run id carries it:

    <ISO 8601 UTC>-<pid, 6 hex digits><random, 4 hex digits>
    2026-09-22T17:04:11Z-0186a13f2c

The timestamp makes the id sort and read like the spec's example, the pid makes liveness a
`kill(pid, 0)` away, and the random tail keeps two runs started by one process in the same
second apart. An active entry is stale when that pid is gone. A run id that does not carry
a pid — one written by an older client, or by a client on another host — is reported as
`stale: null`, "not known": claiming a live run is dead would hand its issues to a second
agent, which is the failure the queue exists to prevent. `cancel` always works, so an entry
whose liveness cannot be determined is never stuck.

Pid reuse is the known limit: a recycled pid reads as alive, and the entry stays locked
until someone cancels it. That is the safe direction of the error.

A run started by a process that exits immediately — a one-shot `sio issues enqueue`
queueing work for a session to pick up — MUST name no owner (R-ISSUE-018, 1.12.0): its pid
would be gone the moment the command returned, and the entry would read stale while an
agent session was actively working it. Such a run id has a tail that is deliberately not
ten hex digits, so neither this module nor the app (`RunIdentity.pid(of:)`) finds a pid in
it, and its liveness reads as unknown:

    <ISO 8601 UTC>-unowned-<random, 8 hex digits>
    2026-09-22T17:04:11Z-unowned-3fa9c01b

A **planned** entry (R-ISSUE-030, 1.33.0) is work added to the queue without being started:
"Add to queue" in the app, `enqueue --plan` here. It has no run, so there is nothing whose
liveness could be misread — it is never stale, orphaned or resumed — and it is not *active*,
so it locks nothing (R-ISSUE-017). It does *hold* its issue against a second trigger
(R-ISSUE-016). `dispatch` starts planned entries: it re-checks each gate, gives the valid
ones one run per role session and sets them `waiting`.
"""

from __future__ import annotations

import os
import re
import secrets
from datetime import datetime, timezone

from .model import IssueError

ACTIONS = ("review", "implement", "apply")
STATES = ("planned", "waiting", "in-progress", "done", "failed", "cancelled")
ACTIVE = ("waiting", "in-progress")
# What blocks a second trigger on the issue (R-ISSUE-016): an active entry or a planned one.
HELD = ("planned",) + ACTIVE
FINISHED = ("done", "failed", "cancelled")
RESULTS = ("done", "failed")
# `active` is not a stored state: it is the filter for "holds the issue right now".
FILTERS = STATES + ("active", "all")

QUEUE_FILE = "queue.md"
QUEUE_VERSION = 1
QUEUE_BODY = "Written only by the issue client. See R-ISSUE-015.\n"

QUEUE_KEY_ORDER = ["version", "entries"]
ENTRY_KEY_ORDER = ["seq", "issue", "action", "state", "run", "queued", "queued-by",
                   "started", "finished"]

# Which lifecycle states an action can be triggered from (R-ISSUE-016): the issue must be
# open for any action; `implement` requires `ready`, or `diagnosed` for a bug, whose flow
# reaches implementation without passing through `ready`; `apply` requires `approved`;
# `review` is ungated, because the states a review is most needed in are the earliest ones.
# `None` means ungated. A per-type entry overrides the default for that issue type.
ACTION_LIFECYCLE = {"review": None, "implement": ("ready",), "apply": ("approved",)}
ACTION_LIFECYCLE_BY_TYPE = {("implement", "bug"): ("ready", "diagnosed")}

# Each queue action's outcome labels (R-ISSUE-018). An action completes when the run holding
# it records one of these: setting it finishes the entry `done` in the same write, so the
# issue's label and the queue can never disagree about whether the work ended (SpecItOut#64).
ACTION_OUTCOMES = {
    "review": ("under-review", "ready", "needs-clarification", "diagnosed", "spec-gap"),
    "implement": ("implemented", "in-review"),
    "verify": ("verified", "in-progress"),
    "apply": ("applied",),
}


def is_outcome(action: str | None, label: str | None) -> bool:
    """Whether `label` records the completion of `action` (R-ISSUE-018)."""
    return bool(label) and label in ACTION_OUTCOMES.get(action or "", ())


# Labels further along than an action's outcomes. An entry whose run has gone, on an issue
# that carries one of these or an outcome, completed without its finish being recorded.
LATER = {
    "review": ("approved", "in-progress", "implemented", "in-review", "verified", "applied"),
    "implement": ("approved", "verified"),
    "verify": (),
    "apply": (),
}

_RUN_RE = re.compile(r"-([0-9a-f]{6})([0-9a-f]{4})$")


def new_run_id(timestamp: str, pid: int | None = None) -> str:
    """A run id for work owned by this process (see the module docstring)."""
    pid = os.getpid() if pid is None else pid
    return f"{timestamp}-{pid & 0xFFFFFF:06x}{secrets.randbelow(0x10000):04x}"


def unowned_run_id(timestamp: str) -> str:
    """A run id that names no owner, for a run minted by a process that exits immediately
    (R-ISSUE-018). Its liveness is unknown, never stale."""
    return f"{timestamp}-unowned-{secrets.randbelow(0x100000000):08x}"


def run_pid(run: str) -> int | None:
    """The owning pid encoded in a run id, or None if it carries none."""
    match = _RUN_RE.search(run or "")
    return int(match.group(1), 16) if match else None


def run_is_alive(run: str) -> bool | None:
    """True, False, or None for "this run id says nothing about liveness"."""
    pid = run_pid(run)
    if pid is None or pid <= 0:
        return None
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True        # someone else's process, but a process
    except OSError:
        return None
    return True


def is_stale(entry: dict) -> bool | None:
    """Whether an entry's run is gone. Only an active entry can be stale."""
    if entry.get("state") not in ACTIVE:
        return False
    alive = run_is_alive(entry.get("run") or "")
    return None if alive is None else not alive


def _instant(text) -> datetime | None:
    try:
        when = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return when if when.tzinfo else when.replace(tzinfo=timezone.utc)


def completed_by(entry: dict, lifecycle: str | None, modified) -> bool:
    """Whether an issue's current label is evidence that this entry's action completed.

    The label must be one of the action's outcomes or a later one, **and** the issue must have
    been written after the entry was queued: review is ungated, so an issue can already sit at
    one of review's outcomes when it is queued, and that label proves nothing about the run.
    Strictly after — timestamps have one-second resolution, and a write in the same second
    may have preceded the queueing. When either is unknown the answer is no, which leaves the
    entry for the developer to resume or release — the safe direction (R-ISSUE-018).
    """
    action = entry.get("action")
    if not is_outcome(action, lifecycle) and lifecycle not in LATER.get(action or "", ()):
        return False
    queued, changed = _instant(entry.get("queued")), _instant(modified)
    return queued is not None and changed is not None and changed > queued


def validate_action(action: str) -> str:
    if action not in ACTIONS:
        raise IssueError(f"unknown action {action!r}; expected one of {', '.join(ACTIONS)}")
    return action


def validate_filter(state: str | None) -> str | None:
    if state is None:
        return None
    if state not in FILTERS:
        raise IssueError(f"unknown queue state {state!r}; expected one of {', '.join(FILTERS)}")
    return None if state == "all" else state


def validate_result(result: str) -> str:
    if result not in RESULTS:
        raise IssueError(f"result must be one of {', '.join(RESULTS)}")
    return result


def allowed_lifecycle(action: str, issue_type: str | None) -> tuple[str, ...] | None:
    """The lifecycle labels `action` can be triggered from for this type; None if ungated."""
    return ACTION_LIFECYCLE_BY_TYPE.get((action, issue_type), ACTION_LIFECYCLE.get(action))


def check_action_allowed(action: str, n: int, lifecycle: str | None, state: str,
                         issue_type: str | None = None) -> None:
    """Refuse an action the issue cannot take from where it stands (R-ISSUE-016)."""
    if state != "open":
        raise IssueError(f"issue {n} is {state}: only an open issue can be queued")
    allowed = allowed_lifecycle(action, issue_type)
    if allowed is not None and lifecycle not in allowed:
        what = f"a {issue_type}" if issue_type else "an issue"
        raise IssueError(f"issue {n} is {lifecycle!r}: {action!r} can only be triggered on {what} "
                         f"that is {' or '.join(repr(a) for a in allowed)} (R-ISSUE-016)")


def entries_of(values: dict) -> list[dict]:
    """The queue's entries, in `seq` order — numeric, never the order in the file."""
    raw = values.get("entries") or []
    if not isinstance(raw, list) or any(not isinstance(e, dict) for e in raw):
        raise IssueError(f"{QUEUE_FILE} is malformed: `entries` must be a list of entries")
    return sorted(raw, key=lambda e: _seq(e))


def _seq(entry: dict) -> int:
    try:
        return int(entry.get("seq"))
    except (TypeError, ValueError):
        raise IssueError(f"{QUEUE_FILE} is malformed: an entry has no numeric `seq`") from None


def next_seq(entries: list[dict]) -> int:
    """Ascending, never reused — so a cancelled entry's number is not handed out again."""
    return max((_seq(e) for e in entries), default=0) + 1


def active_entry(entries: list[dict], n: int) -> dict | None:
    for entry in entries:
        if entry.get("issue") == n and entry.get("state") in ACTIVE:
            return entry
    return None


def held_entry(entries: list[dict], n: int) -> dict | None:
    """The entry that blocks a second trigger on issue `n`: active or planned (R-ISSUE-016)."""
    for entry in entries:
        if entry.get("issue") == n and entry.get("state") in HELD:
            return entry
    return None


def holder(entry: dict) -> str:
    """How a refusal names the entry in the way: its run, or that it is planned."""
    if entry.get("state") == "planned":
        return f"planned for {entry.get('action')} (entry {entry.get('seq')}, no run yet)"
    return f"held by run {entry.get('run')}"


# The role session each action is handed to (R-TERM-008, R-ISSUE-019's table): Review only
# reads and comments, so it runs in the Reviewer; Implement and Apply change files.
ROLES = ("reviewer", "implementer")
ACTION_ROLE = {"review": "reviewer", "implement": "implementer", "apply": "implementer"}


def dependency_order(entries: list[dict], depends: dict[int, set[int]]) -> list[dict]:
    """`entries` in the order given, moved only where a `depends-on` between two of them
    requires it (R-ISSUE-030): a stable topological sort. `depends[n]` is the set of issue
    ids `n` depends on; ids outside `entries` are ignored. A cycle cannot be honoured, so its
    members keep their given order rather than being dropped."""
    issues = [e.get("issue") for e in entries]
    within = {n: {d for d in depends.get(n, ()) if d in issues and d != n} for n in issues}
    placed: list[dict] = []
    done: set[int] = set()
    remaining = list(entries)
    while remaining:
        nxt = next((e for e in remaining if within[e.get("issue")] <= done), remaining[0])
        remaining.remove(nxt)
        placed.append(nxt)
        done.add(nxt.get("issue"))
    return placed


def first_unfinished(entries: list[dict]) -> dict | None:
    """The entry a resume continues from: the first still active, in queue order."""
    for entry in entries:
        if entry.get("state") in ACTIVE:
            return entry
    return None


def ordered_entry(entry: dict) -> dict:
    """The entry with its known fields in the format page's order, unknown keys after."""
    out = {k: entry[k] for k in ENTRY_KEY_ORDER if k in entry}
    out.update({k: v for k, v in entry.items() if k not in ENTRY_KEY_ORDER})
    return out


def new_entry(*, seq: int, issue: int, action: str, run: str | None, queued: str, actor: str,
              state: str = "waiting") -> dict:
    return {"seq": seq, "issue": issue, "action": action, "state": state, "run": run,
            "queued": queued, "queued-by": actor, "started": None, "finished": None}


def report(entry: dict) -> dict:
    """An entry as the client reports it: stored fields plus the derived ones.

    `stopped_without_completing`: the run has gone and the entry is still active. A read
    settles first every such entry whose issue carries the action's outcome, so what is left
    is work that stopped short — shown with Resume and Release (R-ISSUE-018)."""
    stale = is_stale(entry)
    return {"seq": _seq(entry), "issue": entry.get("issue"), "action": entry.get("action"),
            "state": entry.get("state"), "run": entry.get("run") or None, "queued": entry.get("queued"),
            "queued_by": entry.get("queued-by"), "started": entry.get("started") or None,
            "finished": entry.get("finished") or None,
            "active": entry.get("state") in ACTIVE, "planned": entry.get("state") == "planned",
            "stale": stale,
            "stopped_without_completing": stale is True}


def issue_queue_state(entries: list[dict], n: int) -> dict | None:
    """An issue's queue state — derived from the queue, never stored on the issue. A planned
    entry is reported too: the issue shows it, with Start and Remove (R-ISSUE-019)."""
    entry = held_entry(entries, n)
    return report(entry) if entry else None
