---
id: TC-2
title: Query event fields
verifies: [C2]
---

`runtime/tests/test_vault_logfields.py` `TotalsAndRunTests.test_search_logs_total_and_returned`,
`test_context_logs_total_seed_matches`, `test_output_is_unchanged_by_the_count`,
`test_every_event_carries_the_run_and_session_when_set` and `test_run_and_session_are_absent_rather_than_empty`;
`runtime/tests/test_vault_querylog.py` `MatchModeTests.test_context_reports_and_logs_the_match_mode` and
`test_no_match_logs_no_match_mode`; `runtime/tests/test_vault_telemetry.py` `CollectResultsTests.*`.
