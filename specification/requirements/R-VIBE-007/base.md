---
id: R-VIBE-007
title: Run state transitions
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 7
source: [F-VIBE-4]
constrained_by: [M-VIBE-1]
reverse_engineered: true
hash: 0197d724535b
---

C1: `vio run` MUST keep the run state in `.specitout/run.json` of the main worktree, written by replacing a temporary file, and MUST read a missing or unreadable file as `{"state": "stopped"}`.
C2: `vio run play` MUST set the state `playing`; from `interrupted` or `pausing` with a run id it MUST keep that run id and report `resume_first: true` and `next: "vio issues resume --project <main>"`; otherwise, unless already playing, it MUST start the run id `vibe-<YYYYmmdd-HHMMSS>`.
C3: `vio run play` MUST hand the planned queue entries to the run with `vio issues dispatch --run <run> --actor <actor>`, the actor being `SPECITOUT_ACTOR` or else `agent:vibe-run`, and report their number in `dispatched`, or the failure in `dispatch_error`.
C4: `vio run play` MUST be refused when the run state is frozen ("the prototype is frozen at <tag>; nothing more runs here").
C5: `vio run pause` MUST change `playing` to `pausing` and leave any other state unchanged.
C6: `vio run stop` MUST set `interrupted` when the state was `playing` or `pausing` and an in-progress queue entry belongs to the run (or to no run), and `stopped` otherwise, reporting those entries in `held`.
C7: Each play, pause and stop MUST set `since`, append `{at, from, to}` to `history`, keep the last 20 history entries, and report `project`, `state`, `was` and `run`.
<!-- file: TC-1.md -->
---
id: TC-1
title: Play, pause, stop and resume
verifies: [C1, C2, C3, C5, C6]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_03_issues_and_run_control` — `status` starts `stopped`; `play` without `SPECITOUT_ACTOR` gives `playing`, `dispatched: 2` and no `dispatch_error`; after starting issue 1, `pause` gives `pausing`, `stop` gives `interrupted`, `play` gives `resume_first: true` and the same run id; `.specitout/run.json` exists and is not in `git status`.
<!-- file: TC-2.md -->
---
id: TC-2
title: Frozen prototype
verifies: [C4]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_12_graduate_freeze` — after `--freeze --apply`, `vio run play` exits 1.
<!-- file: TC-3.md -->
---
id: TC-3
title: History
verifies: [C7]
---

After 25 play/pause/stop calls, `history` in `.specitout/run.json` has 20 entries, the last with `to` equal to the reported `state`. No automated test yet.
<!-- file: prose.md -->
Pausing is cooperative: the current issue finishes and `vio run next` then stops the run. Stopping
while an issue is held marks the run interrupted so the next play recovers it first (policy vibe-queue).
