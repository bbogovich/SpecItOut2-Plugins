---
id: A-VAULT-3.CR-2
target: A-VAULT-3
kind: clarification
version: 0.5.9
date: 2026-12-14
issue: "#20"
summary: "as built (#20): the hybrid label is built in query_search.py; the facade carries no copy"
from: 7e61f9bbc994
to: 700e66f3e596
---

## Clauses

(none)

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -4 +4,3 @@
 The code is `query.py`, a façade that re-exports every name its importers use, over four modules (search, context, graph, read) and a leaf of shared helpers. Imports run one way: the leaf first, then search and read, then context and graph.
+
+The label that names the hybrid ranking (`hybrid: full-text <ranking> + chunk vectors …`) is built in `query_search.py`, where the vector list is made; the façade carries no copy of it, and the test of the label (`runtime/tests/test_vault_assessment_2026_11_18.py`) reads that module.
```
