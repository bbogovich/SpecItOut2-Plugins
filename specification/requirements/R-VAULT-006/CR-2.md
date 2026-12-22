---
id: R-VAULT-006.CR-2
target: R-VAULT-006
kind: correction
version: 0.10.9
date: 2026-12-21
issue: "#40"
summary: "as built (#40): followed projects (one step, scope.projects/projects_followed), unregistered_projects in doctor, keyword-is-project warning and project handoff daily-log tests named"
from: fd658eb33571
to: 02ca572f7c1b
---

## Clauses

(none)

## Files

```diff
--- a/TC-4.md
+++ b/TC-4.md
@@ -6,2 +6,4 @@
 
-To be written by #40 in `runtime/tests/`: with `hackcad` both a carried keyword and an inventory id, `search x --keyword hackcad` returns its results with a warning naming `--project hackcad`.
+`runtime/tests/test_vault_project_scope.py` `KeywordProjectWarningTests.test_a_carried_keyword_that_is_a_project_id_warns`
+(with `hackcad` both a carried keyword and an inventory id, `search` and `context` with `--keyword hackcad` return their
+results and a `warning` naming `--project hackcad`) and `test_an_ordinary_keyword_does_not_warn`.
```
