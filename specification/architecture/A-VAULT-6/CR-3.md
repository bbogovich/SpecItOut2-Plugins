---
id: A-VAULT-6.CR-3
target: A-VAULT-6
kind: correction
version: 0.11.2
date: 2026-12-28
issue: "#39"
summary: "as built (#39): search --hybrid leaves handoff questions to recency; absent_not_captured reads the query-log database, counts and limits; tests named"
from: 77ff7ca86f72
to: cdb19d9b628b
---

## Clauses

@ P1 edit
~ provides: `record`, `feedback`, `record_read`, `record_capture`, `stats`, `recent`, `backfill_captures`, {+`absent_not_captured`, +}`project_scope`, `is_test_actor`, `is_compare_actor` (`runtime/specitout/vault/querylog.py`)

## Files

(none)
