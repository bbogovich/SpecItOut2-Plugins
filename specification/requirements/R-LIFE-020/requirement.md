---
id: R-LIFE-020
title: Queue plan in waves
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-8]
reverse_engineered: true
hash: 1a53edb8be3e
---

C1: `sio plan` MUST place the project's open issues in waves, each wave holding the issues whose open local dependencies are all in earlier waves, ordered by priority (`critical`, `high`, `medium`, `low`, none) then number.
C2: Each entry MUST give `id`, `title`, `type`, `label`, `priority` and `waits_on` (dependencies on other projects' issues).
C3: Issues left over by a dependency cycle MUST be listed in `cycle_or_blocked_by_cycle`.
C4: `next` MUST list the first wave's issues at `ready` or `diagnosed`, and `held` the issues of active queue entries.
