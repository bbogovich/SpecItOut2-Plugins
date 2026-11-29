---
id: R-VIBE-008
title: Choosing the next issue
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 8
source: [F-VIBE-4]
requires: [R-VIBE-007]
reverse_engineered: true
hash: a98c047112bc
---

C1: `vio run next` on a `pausing` run MUST set it `stopped` and return no issue, with the reason "paused: the run has stopped".
C2: `vio run next` on a run that is neither playing nor pausing MUST return no issue, with a reason saying to `vio run play` first.
C3: `vio run next` MUST first hand planned entries to the run, and MUST return no issue with `dispatch_error` when that fails, never reporting an empty queue in its place.
C4: When the run holds an in-progress entry, `vio run next` MUST return that issue with `held: true`.
C5: Otherwise it MUST return the first waiting entry of the run, in queue order, whose `depends_on` issues are all closed and none closed as not planned; a dependency in another project MUST count as unfinished.
C6: When every waiting entry depends on unfinished work, it MUST return no issue, with `blocked` listing each entry and the issues it waits for.
C7: When the run has no waiting entry, it MUST set the run `stopped` and return the reason "queue empty: the run has stopped".
C8: When `vio run next` changes the state, it MUST record `since` and a `history` entry.
