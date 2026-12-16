---
id: A-VAULT-3.CR-4
target: A-VAULT-3
kind: correction
version: 0.7.3
date: 2026-12-16
issue: "#25"
summary: "as built (#25): the facades api.py and query.py re-export public names and the private names callers reach, not every helper"
from: f864cfa6c753
to: 4e963d402eae
---

## Clauses

@ P1 edit
~ provides: `search`, `search_signal`, `recency_search`, `context`, `neighborhood`, `find_path`, `route` (`query_search.py`: `search`, `search_signal`, `recency_search`; `query_context.py`: `context`, `neighborhood`, `node_detail`; `query_graph.py`: `find_path`, `route`; all re-exported by the façade `query.py`, which keeps every [-name-]{+public function and the names+} its importers [-use)-]{+use, among them `STOPWORDS`, the `CONTEXT_*` and `ROUTE_*` constants and the private `_entity_list`, `_passage` and `_hybrid_seeds`)+}

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -3,3 +3,3 @@
 
-The code is `query.py`, a façade that re-exports every name its importers use, over four modules (search, context, graph, read) and a leaf of shared helpers. Imports run one way: the leaf first, then search and read, then context and graph.
+The code is `query.py`, a façade that re-exports every public function and every name its importers use (the helpers and constants the four modules share are imported from their own modules, #25), over four modules (search, context, graph, read) and a leaf of shared helpers. Imports run one way: the leaf first, then search and read, then context and graph.
 
```
