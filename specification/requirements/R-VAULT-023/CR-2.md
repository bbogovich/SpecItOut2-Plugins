---
id: R-VAULT-023.CR-2
target: R-VAULT-023
kind: correction
version: 0.10.4
date: 2026-12-21
issue: "#34"
summary: "as built (#34): baseline set and replay options, defaults and figures; project scope as a list; compare-actor and project-scope tests named; A-VAULT-6 provides the replay"
from: 0ad62be3867e
to: 7e932b6afbcd
---

## Clauses

@ C9 edit
~ `feedback recent` MUST show each query's project scope (`project`, the ids given to [-`--project`)-]{+`--project` as a list, `[]` when unscoped)+} beside its keyword, and `feedback stats --by project` MUST group the queries by that scope, {+several ids joined by commas and +}unscoped queries under `""`.

## Files

```diff
--- a/TC-4.md
+++ b/TC-4.md
@@ -6,2 +6,4 @@
 
-To be written by #34 in `runtime/tests/`: a query logged with `--project hackcad` shows `project: ["hackcad"]` in `feedback recent` and is counted under `hackcad` by `feedback stats --by project`.
+`runtime/tests/test_vault_baseline.py` `ProjectScopeTests.test_recent_shows_and_stats_groups_by_project`: a query
+logged with `--project hackcad` shows `project: ["hackcad"]` in `feedback recent`, an unscoped one `[]`, and
+`feedback stats --by project` counts them under `hackcad` and `""`.
```
