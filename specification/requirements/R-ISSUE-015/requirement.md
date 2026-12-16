---
id: R-ISSUE-015
title: The work queue file
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 526cdc71df1d
source: [F-ISSUE-5]
constrained_by: [A-ISSUE-7]
decisions: [ADR-ISSUE-3]
order: 15
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: Each project's work queue MUST be one file, `queue.md`, at the root of the `issues` branch, with front matter `version: 1` and `entries`, written only by the issue client and committed on every change.
C2: Each entry MUST record `seq`, `issue`, `action` (`review`, `implement` or `apply`), `state` (`planned`, `waiting`, `in-progress`, `done`, `failed` or `cancelled`), `run`, `queued`, `queued-by`, `started` and `finished`, in that order, one field per line.
C3: `seq` MUST ascend and never be reused, and entries MUST be read in `seq` order whatever their order in the file.
C4: A project that has never queued anything MUST read as an empty queue.
C5: The queue MUST NOT be stored in the issue index, and an issue's queue state MUST be derived from the queue on every read (`show` → `queue`) and never written onto the issue.
C6: Keys in `queue.md` that the client does not know MUST survive a write.
C7: The issue client MUST refuse a malformed queue (`entries` not a list of maps, or an entry without a numeric `seq`), naming `queue.md`.
C8: A run owned by a long-lived process MUST have the id `<UTC time>-<pid, 6 hex digits><random, 4 hex digits>`; a run minted by a command that exits at once MUST have `<UTC time>-unowned-<random, 8 hex digits>`.
C9: `sio issues queue [--state S]` MUST list the entries in order, history included, with `count`, `active` and `stale` totals; `--state active` means `waiting` or `in-progress`.
