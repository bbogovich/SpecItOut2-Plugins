---
id: A-DOCS-1.CR-2
target: A-DOCS-1
kind: correction
version: 0.7.1
date: 2026-12-16
issue: "#23"
summary: "as audited (#23): names the module that holds each function after the splits (node_detail in query_context.py; dump_fm in sio_items.py; sio_docs.py an entry point over sibling modules)"
from: 12548ad717cf
to: 03b26301ea38
---

## Clauses

(none)

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -1 +1 @@
-The commands people and agents run; one module, `shared/lib/sio_docs.py`, shipped by every plugin (IMPL.DOCS).
+The commands people and agents run; one entry point, `shared/lib/sio_docs.py`, over the sibling modules `sio_items.py`, `sio_changes.py`, `sio_tiers.py`, `sio_build.py` and `sio_ledger.py`, shipped by every plugin (IMPL.DOCS).
```
