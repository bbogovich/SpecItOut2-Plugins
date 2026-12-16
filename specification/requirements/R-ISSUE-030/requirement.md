---
id: R-ISSUE-030
title: Planned entries and dispatch
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 82e3bb87c9b1
source: [F-ISSUE-5]
requires: [R-ISSUE-016, R-ISSUE-012]
constrained_by: [A-ISSUE-2, A-ISSUE-7]
order: 30
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `issues enqueue … --plan` MUST append `planned` entries with no run and hand nothing off; `--plan` with `--run` MUST be refused.
C2: A planned entry MUST hold its issue against a second trigger, MUST NOT lock it, and MUST never be reported stale or resumed.
C3: Triggering the same action on an issue with a planned entry MUST start that entry in place (giving it the run and setting it `waiting`) instead of appending another; a different action MUST be refused, naming the planned entry.
C4: `issues dispatch [<id>…] [--run r1,r2]` MUST start the named planned entries, or all of them, in one write; naming an issue with no planned entry MUST be refused and start nothing.
C5: Dispatch MUST re-check each entry against R-ISSUE-016.C5 for the issue's current state; an entry that fails, and any entry depending on it within this project, MUST stay planned and be reported under `skipped` with the reason.
C6: Dispatch MUST keep the started entries in the order they were added, moved only where a `depends-on` between two of them requires it; members of a cycle keep their order.
C7: Dispatch MUST give one run per role — `reviewer` for review, `implementer` for implement and apply — taking `--run` values in the order the roles first appear and minting unowned runs for any left; fewer runs than roles MUST be refused.
C8: The dispatch result MUST list per role its run and the `order` of its issues, the `started` entries and the `skipped` ones.
