---
id: R-VAULT-006.CR-1
target: R-VAULT-006
kind: revision
version: 0.10.0
date: 2026-12-20
issue: "#34"
summary: "#34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42)"
from: 76cc845d53d0
to: fd658eb33571
---

## Clauses

@ C10 insert after C9
+ A `--keyword` that notes carry and that is also a project id MUST run as given, and the answer MUST carry a `warning` naming `--project <k>`.

## Files

```diff
--- /dev/null
+++ b/TC-4.md
@@ -0,0 +1,7 @@
+---
+id: TC-4
+title: A keyword that is a project id
+verifies: [C10]
+---
+
+To be written by #40 in `runtime/tests/`: with `hackcad` both a carried keyword and an inventory id, `search x --keyword hackcad` returns its results with a warning naming `--project hackcad`.
--- a/prose.md
+++ b/prose.md
@@ -5 +5,3 @@
 Migrated from R-VAULT-006 of the earlier specification (SRC-17); the project scope is new.
+
+A project id used as a keyword silently narrowed a query to the few notes that carry it as a keyword (VP-26).
```
