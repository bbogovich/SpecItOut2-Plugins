---
id: A-LIFE-1.CR-2
target: A-LIFE-1
kind: clarification
version: 0.5.5
date: 2026-12-14
issue: "#19"
summary: "as built (#19): the helpers the lifecycle modules share are in lifecycle_common.py, which imports no sibling"
from: 1f49a72ac872
to: fb2deb39a707
---

## Clauses

@ P1 edit
~ provides: `sio env`, `init`, `context`, `change start|record|validate|apply|drafts`, `handoff`, `reconcile` and `source add|ingest`: `shared/scripts/lifecycle.py` is the entry point (the parser, [-`main`, `env`, `context`-]{+`main`+} and{+ `context`), `lifecycle_common.py` holds+} the shared [-helpers),-]{+helpers,+} and `lifecycle_init.py` (init), `lifecycle_change.py` (change, handoff, reconcile, the approval gate) and `lifecycle_sources.py` (source) hold the commands
@ K4 replace
- `lifecycle.py` MUST stay the only file the launchers run and the one place that defines the shared helpers; `lifecycle_init`, `lifecycle_change` and `lifecycle_sources` MUST import them from `lifecycle` (also when it runs as a script or is loaded by path) and MUST NOT import one another except `lifecycle_change` importing the layout tables of `lifecycle_init`.
+ `lifecycle_common.py` MUST import no sibling module and hold the helpers the other modules share (`ROOT`, `TT`, `SIO`, `TEMPLATES`, `run`, `docs`, `sio`, `find_project`, `env`, `tier_roots`, `docs_root`, `is_prototype`); `lifecycle_init`, `lifecycle_change`, `lifecycle_sources` and `lifecycle` MUST import them from it, so the modules have no import cycle (`lifecycle_change` also imports the layout tables of `lifecycle_init`), and `lifecycle.py` MUST stay the only file the launchers run.

## Files

(none)
