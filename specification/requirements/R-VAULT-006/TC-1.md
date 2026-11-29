---
id: TC-1
title: Keyword scope in matches and expansion
verifies: [C1, C2, C3]
---

`runtime/tests/test_vault_retrieval.py` `RetrievalTest.test_a_keyword_excludes_notes_that_lack_it` and
`test_the_keyword_also_scopes_graph_expansion`; `runtime/tests/test_vault_scope.py`
`TuningTests.test_keyword_scopes_inside_fts_and_expansion`. C3: the same query with and without a keyword
every match carries returns the same scores (No automated test yet. for that comparison).
