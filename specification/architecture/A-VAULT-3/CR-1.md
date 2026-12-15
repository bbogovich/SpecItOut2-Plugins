---
id: A-VAULT-3.CR-1
target: A-VAULT-3
kind: editorial
version: 0.5.7
date: 2026-12-14
issue: 17
summary: "as built (#17): the query engine is split into query_search, query_context, query_graph, query_read and a leaf query_util behind the query.py façade"
from: 2aa23a804010
to: 7e61f9bbc994
---

## Clauses

@ P1 replace
- provides: `search`, `search_signal`, `recency_search`, `context`, `neighborhood`, `find_path`, `route` (`runtime/specitout/vault/query.py`)
+ provides: `search`, `search_signal`, `recency_search`, `context`, `neighborhood`, `find_path`, `route` (`query_search.py`: `search`, `search_signal`, `recency_search`; `query_context.py`: `context`, `neighborhood`; `query_graph.py`: `find_path`, `route`; all re-exported by the façade `query.py`, which keeps every name its importers use)
@ P2 edit
~ provides: `read_note`, `node_detail`, `list_tags`, `list_keywords`, `list_area`, `list_recent`, `stats`, `doctor`, `session_check`, `resolve_path`{+ (`query_read.py`, also re-exported by `query.py`; `query_util.py` is the leaf the four share)+}

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -2 +2,3 @@
 defaults, windows, boosts) records the measurement that set it in a code comment.
+
+The code is `query.py`, a façade that re-exports every name its importers use, over four modules (search, context, graph, read) and a leaf of shared helpers. Imports run one way: the leaf first, then search and read, then context and graph.
```
