---
id: A-VAULT-3.CR-5
target: A-VAULT-3
kind: correction
version: 0.11.2
date: 2026-12-28
issue: "#39"
summary: "as built (#39): search --hybrid leaves handoff questions to recency; absent_not_captured reads the query-log database, counts and limits; tests named"
from: 4e963d402eae
to: fc80d5bd3fe0
---

## Clauses

@ P1 edit
~ provides: `search`, `search_signal`, `recency_search`,{+ `hybrid_search`,+} `context`, `neighborhood`, `find_path`, `route` (`query_search.py`: `search`, `search_signal`, `recency_search`; `query_context.py`:{+ `hybrid_search`,+} `context`, `neighborhood`, `node_detail`; `query_graph.py`: `find_path`, `route`; all re-exported by the façade `query.py`, which keeps every public function and the names its importers use, among them `STOPWORDS`, the `CONTEXT_*` and `ROUTE_*` constants and the private `_entity_list`, `_passage` and `_hybrid_seeds`)

## Files

(none)
