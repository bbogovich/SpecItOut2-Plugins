---
id: TC-1
title: JSON on every path
verifies: [C1, C2, C3]
---

`runtime/tests/test_issues_local.py`, `TestCliContract.test_success_error_and_usage_are_all_json_on_stdout`:
a created issue (exit 0), a refused label (exit 1 with `error`) and a missing argument (exit 2, `usage` in
`error`) are all JSON on standard output. C3's unexpected-exception branch: no automated test yet.
