---
id: A-VAULT-3
title: Query engine
status: active
version: 0.11.2
rev: 5
page: ARCH.VAULT
slot: elements
order: 3
level: module
realizes: [F-VAULT-3, F-VAULT-4, F-VAULT-9]
decisions: [ADR-VAULT-3]
reverse_engineered: true
hash: fc80d5bd3fe0
refs: [A-VAULT-2, A-VAULT-5]
---

P1: provides: `search`, `search_signal`, `recency_search`, `hybrid_search`, `context`, `neighborhood`, `find_path`, `route` (`query_search.py`: `search`, `search_signal`, `recency_search`; `query_context.py`: `hybrid_search`, `context`, `neighborhood`, `node_detail`; `query_graph.py`: `find_path`, `route`; all re-exported by the façade `query.py`, which keeps every public function and the names its importers use, among them `STOPWORDS`, the `CONTEXT_*` and `ROUTE_*` constants and the private `_entity_list`, `_passage` and `_hybrid_seeds`)
P2: provides: `read_note`, `list_tags`, `list_keywords`, `list_area`, `list_recent`, `stats`, `doctor`, `session_check`, `resolve_path` (`query_read.py`, also re-exported by `query.py`; `query_util.py` is the leaf the four share)
P3: provides: `brief_context` and `wants_brief` (`brief.py`)
P4: provides: `tree`, `schema`, `run_sql` (`inspection.py`)
U1: uses A-VAULT-2 — a read-only connection to the index
U2: uses A-VAULT-5 — the vector list, the thresholds and the reranker
K1: The query engine MUST open the index read-only.
K2: The query engine MUST order its results deterministically: scores rounded to three decimals, ties broken by path collation.
K3: The query engine MUST apply scope inside the candidate query, not after it.
