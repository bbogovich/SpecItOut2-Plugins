---
id: A-VAULT-6.CR-2
target: A-VAULT-6
kind: correction
version: 0.10.4
date: 2026-12-21
issue: "#34"
summary: "as built (#34): baseline set and replay options, defaults and figures; project scope as a list; compare-actor and project-scope tests named; A-VAULT-6 provides the replay"
from: 38a3e25b210b
to: 77ff7ca86f72
---

## Clauses

@ P1 edit
~ provides: `record`, `feedback`, `record_read`, `record_capture`, `stats`, `recent`, [-`backfill_captures`-]{+`backfill_captures`, `project_scope`, `is_test_actor`, `is_compare_actor`+} (`runtime/specitout/vault/querylog.py`)
@ P5 insert after P4
+ provides: the baseline set and its replay, `runtime/eval/make_baseline.py` and `run_eval.py replay` (`replay_argv`, `returned_paths`, `replay_figures`, `replay_compare`); development only, not shipped

## Files

(none)
