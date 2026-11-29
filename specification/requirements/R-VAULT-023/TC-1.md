---
id: TC-1
title: Ids and the transaction record
verifies: [C1, C2, C4, C5]
---

`runtime/tests/test_vectors.py` `TestQueryTransactions.test_feedback_round_trip_and_survives_index_rebuild`;
`runtime/tests/test_vault_querylog.py` `QueryLogIsolationTests.test_daily_log_carries_the_query_id_and_errors_are_recorded`;
`runtime/tests/test_vault_assessment_2026_11_25.py` `FeedbackTests.test_question_checks`.
