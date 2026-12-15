---
id: R-VIBE-007
title: Run state transitions
status: active
version: 0.5.1
rev: 2
page: VIBE.1
slot: reqs
order: 7
source: [F-VIBE-4, SRC-21]
constrained_by: [M-VIBE-1]
reverse_engineered: true
hash: 3f01aa9b8d08
---

C1: `vio run` MUST keep the run state in `.specitout/run.json` of the main worktree, written by replacing a temporary file, and MUST read a missing or unreadable file as `{"state": "stopped"}`.
C2: `vio run play` MUST set the state `playing`; from `interrupted` or `pausing` with a run id it MUST keep that run id and report `resume_first: true` and `next: "vio issues resume --project <main>"`; otherwise, unless already playing, it MUST start the run id `vibe-<YYYYmmdd-HHMMSS>`.
C3: `vio run play` MUST hand the planned queue entries to the run with `vio issues dispatch --run <run> --actor <actor>`, the actor being `SPECITOUT_ACTOR` or else `agent:vibe-run`, and report their number in `dispatched`, or the failure in `dispatch_error`.
C4: `vio run play` MUST be refused when the run state is frozen ("the prototype is frozen at <tag>; nothing more runs here").
C5: `vio run pause` MUST change `playing` to `pausing` and leave any other state unchanged.
C6: `vio run stop` MUST set `interrupted` when the state was `playing` or `pausing` and an in-progress queue entry belongs to the run (or to no run), and `stopped` otherwise, reporting those entries in `held`.
C7: Each play, pause and stop MUST set `since`, append `{at, from, to}` to `history`, keep the last 20 history entries, and report `project`, `state`, `was` and `run`.
C8: `vio run play --allow-red` MUST record `allow_red: true` in the run state for that run id and report it; a new run id MUST start without it.
C9: `vio run` MUST refuse `--allow-red` with any operation other than `play` as a usage error (exit 2).
