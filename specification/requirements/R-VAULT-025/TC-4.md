---
id: TC-4
title: Compare actors and absences never captured
verifies: [C8, C9]
---

C8: `runtime/tests/test_vault_baseline.py` `CompareActorCurationTests.test_compare_and_bench_actors_are_left_out_unless_asked_for`:
a log with one developer, one `agent:compare` and one `bench:…` query counts one query and reports
`compare_excluded: 2`, and three with `--include-compare`.

C9: `runtime/tests/test_vault_capture_checks.py` `AbsentNotCapturedTests`: an absence with no capture after it is listed with its id, text and session; a
capture in the same session within 120 minutes answers it, and one in another session, before the query or after
the window does not; only the latest report counts; test and compare actors are listed only with their flags;
`--limit` cuts the list, not the count; a missing query log gives an empty list and is not created.
