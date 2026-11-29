---
id: F-ISSUE-5
title: A durable work queue with run ownership
status: active
version: 0.2.0
rev: 0
page: FEAT.ISSUE
slot: features
hash: 7a713f91a708
source: [SRC-8, SRC-11, SRC-15, SRC-17]
order: 5
reverse_engineered: true
---

G1: Triggered work (review, implement, apply) must survive crashes and must never be worked by two sessions at once.
C1: Each project has an ordered, durable work queue; each entry names the issue, the action and the run that owns it.
C2: An issue holds at most one live entry, and a batch is queued all or nothing.
C3: While a run holds an issue, other runs cannot change it, but anyone may comment.
C4: A run marks its entry started and finished; setting the action's outcome label finishes it in the same write.
C5: Work can be planned without a run and started later as one ordered pass, one run per role.
C6: A crashed run's entries stay as they were, are reported stale once the run is known to be gone, and can be resumed or cancelled.
AC1: `sio issues enqueue 1 2 --action implement`, where #2 is already held, queues neither and names the holding run.
AC2: While #1 is `in-progress` for run R, `sio issues label 1 --set ready` without `--run R` exits 1, and `sio issues comment 1` succeeds.
AC3: `sio issues finish 1 --run R --result done --outcome implemented` sets the label and finishes the entry; a second identical call reports `already: true`.
AC4: `sio issues enqueue … --plan` then `sio issues dispatch` starts the entries in the order they were added, adjusted only for `depends-on`.
AC5: Rebuilding the issue index leaves the queue unchanged.
