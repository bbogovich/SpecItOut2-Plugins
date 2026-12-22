---
id: TC-4
title: Compare actors and absences never captured
verifies: [C8, C9]
---

C8: `runtime/tests/test_vault_baseline.py` `CompareActorCurationTests.test_compare_and_bench_actors_are_left_out_unless_asked_for`:
a log with one developer, one `agent:compare` and one `bench:…` query counts one query and reports
`compare_excluded: 2`, and three with `--include-compare`.

C9: to be written by #39 in `runtime/tests/`: a query reported `--absent` with no capture after it is listed in
`absent_not_captured`, one followed by a capture in the same session within 120 minutes is not.
