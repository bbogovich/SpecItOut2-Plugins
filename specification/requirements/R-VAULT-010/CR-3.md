---
id: R-VAULT-010.CR-3
target: R-VAULT-010
kind: correction
version: 0.10.9
date: 2026-12-21
issue: "#40"
summary: "as built (#40): followed projects (one step, scope.projects/projects_followed), unregistered_projects in doctor, keyword-is-project warning and project handoff daily-log tests named"
from: 7404e414d307
to: 103d5e549843
---

## Clauses

(none)

## Files

```diff
--- a/TC-4.md
+++ b/TC-4.md
@@ -6,2 +6,2 @@
 
-C7: `runtime/tests/test_vault_latest_and_embedded_text.py` `LatestResultTests.test_latest_question_puts_the_newer_note_first`, `test_other_questions_keep_the_score_order` (two evaluation notes a month apart, the older scoring a little higher within the band: the newer first for "latest retrieval evaluation" in `search` and `context`, the score order otherwise) and `test_only_near_ties_of_one_type_move`. C8: to be written by #40: a handoff query with `--project p` lists a daily log naming `p` and leaves out one that does not.
+C7: `runtime/tests/test_vault_latest_and_embedded_text.py` `LatestResultTests.test_latest_question_puts_the_newer_note_first`, `test_other_questions_keep_the_score_order` (two evaluation notes a month apart, the older scoring a little higher within the band: the newer first for "latest retrieval evaluation" in `search` and `context`, the score order otherwise) and `test_only_near_ties_of_one_type_move`. C8: `runtime/tests/test_vault_project_scope.py` `ProjectHandoffTests.test_project_handoff_lists_only_logs_that_mention_the_project` (with `--project hackcad`, `search` lists the logs naming `HackCAD` or its alias `hack-cad` and `context` leaves out the one that does not) and `test_unscoped_handoff_keeps_every_matching_log`.
```
