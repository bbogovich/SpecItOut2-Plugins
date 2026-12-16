---
id: R-ISSUE-017
title: Queued issues are locked against other runs
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 2fb8322a7a57
source: [F-ISSUE-5]
requires: [R-ISSUE-015]
constrained_by: [A-ISSUE-2]
order: 17
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: While an issue holds a `waiting` or `in-progress` entry, the issue client MUST refuse `edit`, `label`, `close` and `reopen` from any caller that does not identify itself as that entry's run (`--run`, `SPECITOUT_RUN` or `X-SpecItOut-Run`).
C2: The refusal MUST name the holding run, who queued it, and the ways forward (comment, `--run`, `sio issues cancel`).
C3: Comments MUST never be locked.
C4: A finished, cancelled or planned entry MUST NOT lock its issue.
C5: `issues cancel <id>` MUST cancel that issue's active or planned entry, and `issues cancel --run R` every active entry of run R; exactly one of the two MUST be given.
C6: Cancelling MUST set the entries `cancelled` with `finished`, and commit the queue before any comment is written.
C7: The issue client MUST comment on the issue of each cancelled entry that had a run: `Queue entry <seq> (<action>, run <run>) was cancelled by <actor>.`, followed by `--reason` when given; removing a planned entry MUST NOT add a comment.
C8: A comment that fails after the release MUST be reported under `comment_failures`, and MUST NOT undo the release.
