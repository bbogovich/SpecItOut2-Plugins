---
id: R-VAULT-023.CR-1
target: R-VAULT-023
kind: revision
version: 0.10.0
date: 2026-12-20
issue: "#34"
summary: "#34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42)"
from: 28dadecf9733
to: 0ad62be3867e
---

## Clauses

@ C9 insert after C8
+ `feedback recent` MUST show each query's project scope (`project`, the ids given to `--project`) beside its keyword, and `feedback stats --by project` MUST group the queries by that scope, unscoped queries under `""`.

## Files

```diff
--- /dev/null
+++ b/TC-4.md
@@ -0,0 +1,7 @@
+---
+id: TC-4
+title: Project scope in feedback reports
+verifies: [C9]
+---
+
+To be written by #34 in `runtime/tests/`: a query logged with `--project hackcad` shows `project: ["hackcad"]` in `feedback recent` and is counted under `hackcad` by `feedback stats --by project`.
--- a/prose.md
+++ b/prose.md
@@ -6 +6,3 @@
 live in the query-log database, not in `query_feedback` lines of the daily log, and `vg serve` assigns no id.
+
+A query scoped with `--project` used to show an empty keyword, so a miss caused by the project scope looked unscoped (VP-42).
```
