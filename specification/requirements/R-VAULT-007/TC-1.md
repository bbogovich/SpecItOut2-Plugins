---
id: TC-1
title: bm25 passes and window
verifies: [C1, C2, C3]
---

`runtime/tests/test_vault_scope.py` `TuningTests.test_best_bm25_match_scores_highest` and
`test_any_term_fallback_decided_after_scope`; `runtime/tests/test_vault_retrieval.py`
`RetrievalTest.test_a_scoped_query_still_answers_when_the_all_terms_match_fails` and
`test_search_ranks_the_titled_match_first`; `runtime/tests/test_vault_querylog.py` `MatchModeTests.test_search_logs_which_pass_answered`.
