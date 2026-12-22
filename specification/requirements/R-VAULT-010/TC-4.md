---
id: TC-4
title: Latest results and project handoffs
verifies: [C7, C8]
---

C7: `runtime/tests/test_vault_latest_and_embedded_text.py` `LatestResultTests.test_latest_question_puts_the_newer_note_first`, `test_other_questions_keep_the_score_order` (two evaluation notes a month apart, the older scoring a little higher within the band: the newer first for "latest retrieval evaluation" in `search` and `context`, the score order otherwise) and `test_only_near_ties_of_one_type_move`. C8: to be written by #40: a handoff query with `--project p` lists a daily log naming `p` and leaves out one that does not.
