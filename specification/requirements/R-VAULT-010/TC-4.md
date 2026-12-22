---
id: TC-4
title: Latest results and project handoffs
verifies: [C7, C8]
---

C7: `runtime/tests/test_vault_latest_and_embedded_text.py` `LatestResultTests.test_latest_question_puts_the_newer_note_first`, `test_other_questions_keep_the_score_order` (two evaluation notes a month apart, the older scoring a little higher within the band: the newer first for "latest retrieval evaluation" in `search` and `context`, the score order otherwise) and `test_only_near_ties_of_one_type_move`. C8: `runtime/tests/test_vault_project_scope.py` `ProjectHandoffTests.test_project_handoff_lists_only_logs_that_mention_the_project` (with `--project hackcad`, `search` lists the logs naming `HackCAD` or its alias `hack-cad` and `context` leaves out the one that does not) and `test_unscoped_handoff_keeps_every_matching_log`.
