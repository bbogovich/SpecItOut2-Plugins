---
id: A-VAULT-3
title: Query engine
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: elements
order: 3
level: module
realizes: [F-VAULT-3, F-VAULT-4, F-VAULT-9]
decisions: [ADR-VAULT-3]
reverse_engineered: true
hash: 2aa23a804010
---

P1: provides: `search`, `search_signal`, `recency_search`, `context`, `neighborhood`, `find_path`, `route` (`runtime/specitout/vault/query.py`)
P2: provides: `read_note`, `node_detail`, `list_tags`, `list_keywords`, `list_area`, `list_recent`, `stats`, `doctor`, `session_check`, `resolve_path`
P3: provides: `brief_context` and `wants_brief` (`brief.py`)
P4: provides: `tree`, `schema`, `run_sql` (`inspection.py`)
U1: uses A-VAULT-2 — a read-only connection to the index
U2: uses A-VAULT-5 — the vector list, the thresholds and the reranker
K1: The query engine MUST open the index read-only.
K2: The query engine MUST order its results deterministically: scores rounded to three decimals, ties broken by path collation.
K3: The query engine MUST apply scope inside the candidate query, not after it.
<!-- file: prose.md -->
Search, expansion, paths and routes, reading and the health reports. Every constant here (hop decay, context
defaults, windows, boosts) records the measurement that set it in a code comment.
