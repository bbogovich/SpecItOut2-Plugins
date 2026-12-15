---
id: A-LIFE-1.CR-1
target: A-LIFE-1
kind: clarification
version: 0.5.4
date: 2026-12-14
issue: "#15"
summary: "as built (#15): lifecycle.py is split into lifecycle_init, lifecycle_change and lifecycle_sources; it stays the entry point and re-exports their names"
from: 90ebada26101
to: 1f49a72ac872
---

## Clauses

@ P1 replace
- provides: `sio env`, `init`, `context`, `change start|record|validate|apply|drafts`, `handoff`, `reconcile` and `source add|ingest` (`shared/scripts/lifecycle.py`)
+ provides: `sio env`, `init`, `context`, `change start|record|validate|apply|drafts`, `handoff`, `reconcile` and `source add|ingest`: `shared/scripts/lifecycle.py` is the entry point (the parser, `main`, `env`, `context` and the shared helpers), and `lifecycle_init.py` (init), `lifecycle_change.py` (change, handoff, reconcile, the approval gate) and `lifecycle_sources.py` (source) hold the commands
@ P3 edit
~ provides:{+ every name of the three modules as `lifecycle.<name>`, which re-exports them, so the stage steps, `promote.py`, the tests and VibeItOut's init and graduation import or load `lifecycle.py` as before;+} the layout table `LAYOUTS`, the profile derivation tables and `impl_plan` used by init and its tests
@ K4 insert after K3
+ `lifecycle.py` MUST stay the only file the launchers run and the one place that defines the shared helpers; `lifecycle_init`, `lifecycle_change` and `lifecycle_sources` MUST import them from `lifecycle` (also when it runs as a script or is loaded by path) and MUST NOT import one another except `lifecycle_change` importing the layout tables of `lifecycle_init`.

## Files

(none)
