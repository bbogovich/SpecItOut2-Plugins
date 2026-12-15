---
id: A-VAULT-6
title: Query log, telemetry and curation
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: elements
order: 6
level: module
realizes: [F-VAULT-8]
decisions: [ADR-VAULT-4]
reverse_engineered: true
hash: dc8fc68c32fc
---

P1: provides: `record`, `feedback`, `record_read`, `record_capture`, `stats`, `recent`, `backfill_captures` (`runtime/specitout/vault/querylog.py`)
P2: provides: `publish_event`, `query_event`, `note_created_event`, `collect_results`, `collect_match` (`telemetry.py`)
P3: provides: `curation_report` (`curation.py`) and the proposals ledger `add`, `set_status`, `assess`, `listing`, `show`, `runs` (`proposals.py`)
U1: uses A-VAULT-2 — the index, read-only, for the curation report
U2: uses A-VAULT-5 — `similar_unlinked` for the curation report
D1: owns: M-VAULT-5 (`~/.specitout/vault-log.sqlite`), the daily event logs `vault-YYYY-MM-DD.jsonl` and the ledger `proposals.jsonl`
K1: Logging and publishing MUST never raise into, print during or delay a command.
K2: Each event line MUST be appended with a single `O_APPEND` write.
<!-- file: prose.md -->
What was asked, what came back, what helped, and what the curator should do about it.

Migrated from A-VAULT-3 (telemetry writer) of the earlier specification (SRC-17), extended with the query-log
database and the ledger.
