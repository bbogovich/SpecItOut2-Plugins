---
id: R-DOCS-001.CR-1
target: R-DOCS-001
kind: correction
version: 0.7.1
date: 2026-12-16
issue: "#23"
summary: "as audited (#23): names the module that holds each function after the splits (node_detail in query_context.py; dump_fm in sio_items.py; sio_docs.py an entry point over sibling modules)"
from: 5c7ef3512598
to: a57029670625
---

## Clauses

(none)

## Files

```diff
--- a/TC-2.md
+++ b/TC-2.md
@@ -6,2 +6,2 @@
 
-`dump_fm({'a': 'x: y', 'b': ['p', 'q r'], 'c': None, 'd': '', 'e': '-x'})` in `shared/lib/sio_docs.py` writes `a: "x: y"`, `b: [p, q r]`, `c: ~`, `d: ""`, `e: "-x"`, and `parse_fm` reads `k: [a, "b, c"]` as `['a', 'b, c']` and `n: ~` as null. No automated test yet.
+`dump_fm({'a': 'x: y', 'b': ['p', 'q r'], 'c': None, 'd': '', 'e': '-x'})` in `shared/lib/sio_items.py` writes `a: "x: y"`, `b: [p, q r]`, `c: ~`, `d: ""`, `e: "-x"`, and `parse_fm` reads `k: [a, "b, c"]` as `['a', 'b, c']` and `n: ~` as null. No automated test yet.
```
