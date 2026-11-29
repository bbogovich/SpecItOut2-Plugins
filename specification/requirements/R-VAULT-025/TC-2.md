---
id: TC-2
title: Exclusions and torn lines
verifies: [C4, C5]
---

`runtime/tests/test_vault_logfields.py` `CurationServeTests.test_serve_replays_are_excluded_by_default`;
`runtime/tests/test_vault_querylog.py` `QueryLogIsolationTests.test_test_actor_is_recorded_but_excluded`;
`runtime/tests/test_vault_scope.py` `CurationTests.test_report_from_log` (a torn line in the fixture log).
