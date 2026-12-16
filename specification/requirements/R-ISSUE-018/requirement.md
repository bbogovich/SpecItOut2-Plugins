---
id: R-ISSUE-018
title: Run lifecycle, staleness and resume
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: cec26d5f9e78
source: [F-ISSUE-5]
requires: [R-ISSUE-015]
constrained_by: [A-ISSUE-2, A-ISSUE-7]
decisions: [ADR-ISSUE-3]
order: 18
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `issues start <id> --run R` MUST move R's `waiting` entry for the issue to `in-progress`, setting `started`.
C2: `issues finish <id> --run R --result done|failed` MUST move R's `in-progress` entry to that state, setting `finished`; an entry already in that state MUST be reported with `already: true` and left unchanged.
C3: `start` and `finish` MUST be refused when the run holds no entry for the issue, or its entry is in another state.
C4: The outcome labels of each action MUST be: review `under-review`, `ready`, `needs-clarification`, `diagnosed`, `spec-gap`; implement `implemented`, `in-review`; apply `applied`.
C5: When the run holding an issue's active entry sets one of that action's outcome labels, the issue client MUST finish the entry `done` under the same lock, reported as `queue_finished`.
C6: `finish --outcome L` MUST require `--result done`, refuse a label that is not an outcome of the entry's action, set the label and finish the entry.
C7: An active entry MUST be reported `stale: true` only when its run id carries a pid that no longer exists, and `stale: null` when the id carries no pid or liveness cannot be determined; staleness MUST never be written.
C8: On a read of the queue (`queue`, `resume`), the issue client MUST settle `done` each stale entry whose issue carries an outcome label, or a later one, written after the entry was queued, with a comment by `agent:sio` naming the label as evidence.
C9: `issues resume` MUST report the first `waiting` or `in-progress` entry as `resume_at`, the remaining active entries and the stale ones, and MUST never start a planned entry.
C10: Finished entries MUST be kept as history and MUST NOT block the issue being queued again.
