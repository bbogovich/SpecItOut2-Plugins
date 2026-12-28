---
id: A-VAULT-6
title: Query log, telemetry and curation
status: active
version: 0.11.2
rev: 3
page: ARCH.VAULT
slot: elements
order: 6
level: module
realizes: [F-VAULT-8]
decisions: [ADR-VAULT-4]
reverse_engineered: true
hash: cdb19d9b628b
refs: [A-VAULT-2, A-VAULT-5, M-VAULT-5]
---

P1: provides: `record`, `feedback`, `record_read`, `record_capture`, `stats`, `recent`, `backfill_captures`, `absent_not_captured`, `project_scope`, `is_test_actor`, `is_compare_actor` (`runtime/specitout/vault/querylog.py`)
P2: provides: `publish_event`, `query_event`, `note_created_event`, `collect_results`, `collect_match` (`telemetry.py`)
P3: provides: `curation_report` (`curation.py`) and the proposals ledger `add`, `set_status`, `assess`, `listing`, `show`, `runs` (`proposals.py`)
P4: provides: the evaluation scripts' shared helper `runtime/eval/eval_common.py` (the judge loop, qrels and label files, `dcg`, `fmt`, `boot`, report output) for `stage_eval.py` and `project_eval.py`, which keep their workers, prompts, `per_query` and metric lists; development only, not shipped
P5: provides: the baseline set and its replay, `runtime/eval/make_baseline.py` and `run_eval.py replay` (`replay_argv`, `returned_paths`, `replay_figures`, `replay_compare`); development only, not shipped
U1: uses A-VAULT-2 — the index, read-only, for the curation report
U2: uses A-VAULT-5 — `similar_unlinked` for the curation report
D1: owns: M-VAULT-5 (`~/.specitout/vault-log.sqlite`), the daily event logs `vault-YYYY-MM-DD.jsonl` and the ledger `proposals.jsonl`
K1: Logging and publishing MUST never raise into, print during or delay a command.
K2: Each event line MUST be appended with a single `O_APPEND` write.
