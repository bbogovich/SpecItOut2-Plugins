---
id: R-VIBE-009
title: Run status
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 9
source: [F-VIBE-7]
requires: [R-VIBE-007]
reverse_engineered: true
hash: 4802764399cc
pins: [specification@0.5.1]
---

C1: `vio run status` MUST report `project`, every run-state key except `history`, the version of each item tier (`definition`, `design` when present, `specification`) and `completed_since_audit`.
C2: It MUST report `queue`, the number of queue entries per state, and `active`, the in-progress entries with their issue and run, or `queue_error` when the issue client fails.
C3: It MUST report `open`, the number of open issues per lifecycle label (`none` for an issue without one), and `questions`, the number labelled `needs-clarification`.
C4: `vio run status` MUST NOT change the run state.
