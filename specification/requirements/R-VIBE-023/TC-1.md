---
id: TC-1
title: Errors and exit codes
verifies: [C1, C2, C3, C6]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_14_usage_errors_are_json_exit_2` — `graduate --to` without `--name` exits 2, `run sideways` exits 2 with `error`, `health` outside a prototype exits 1; every `sio()` call in the file fails the test unless the output parses as JSON.
