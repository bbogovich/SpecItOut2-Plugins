---
id: R-ISSUE-016
title: Queue triggers and their gates
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: ef00853a0d1d
source: [F-ISSUE-5]
requires: [R-ISSUE-015]
constrained_by: [A-ISSUE-2, A-ISSUE-7]
order: 16
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `issues enqueue <id>… --action A` MUST append one `waiting` entry per issue, in the order given, sharing one run: `--run`, else `SPECITOUT_RUN`, else a new unowned run.
C2: The issue client MUST refuse a trigger on an issue that holds a `planned`, `waiting` or `in-progress` entry, naming the entry's state and run (or that it is planned), except as R-ISSUE-030.C3 provides.
C3: A batch MUST be all or nothing: every issue is checked before any entry is written, and a refusal says that no issue in the batch was queued.
C4: The issue client MUST refuse an empty batch, an issue named twice in one batch, an issue that does not exist and an unknown action.
C5: The issue client MUST queue only an open issue; `implement` MUST require `ready`, or `diagnosed` for a bug; `apply` MUST require `approved`; `review` is ungated.
C6: These refusals MUST be made by the issue operations, so the CLI and the HTTP API refuse alike.
