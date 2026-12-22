---
id: R-VAULT-010.CR-4
target: R-VAULT-010
kind: correction
version: 0.10.9
date: 2026-12-21
issue: "#40"
summary: "as built (#40): a brief context answer keeps the answer's scope and warning"
from: 103d5e549843
to: 74e69883802d
---

## Clauses

@ C3 edit
~ `context --brief` (or `VG_BRIEF=1`, or `contextFormat: "brief"` in the configuration) MUST print only `queryId`, `query`, `retrieval` (mode, best similarity, weak match),{+ the answer's `scope` and `warning` when it has them,+} `matches` (path, title, type, a status other than active, confidence, section, similarity, and a summary of at most 220 characters unless it restates the title), `linked` (path, title, `via` as `<relation> from <note>`, a summary of at most 140 characters), `hubs_skipped`, `hint` and `next`.

## Files

```diff
--- a/TC-2.md
+++ b/TC-2.md
@@ -8,3 +8,3 @@
 `test_brief_drops_a_summary_that_restates_the_title`, `test_config_can_make_brief_the_default` and
-`test_brief_and_entity_links_are_switches_anywhere_on_the_line`. C4: after `context --brief`, the query log's
+`test_brief_and_entity_links_are_switches_anywhere_on_the_line`; the answer's `scope` and `warning` in a brief answer: `runtime/tests/test_vault_project_scope.py` `FollowedProjectTests.test_project_follows_predecessor_and_related` and `KeywordProjectWarningTests.test_a_carried_keyword_that_is_a_project_id_warns`. C4: after `context --brief`, the query log's
 `query_results` for its id include the context nodes (No automated test yet. for that check).
```
