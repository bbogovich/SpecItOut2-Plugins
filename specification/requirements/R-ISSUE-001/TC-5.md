---
id: TC-5
title: Prototype shim and refusal
verifies: [C5, C10]
---

`VibeItOut/tests/test_vibe.py` `test_03_issues_and_run_control` (issues created, labelled and queued through `vio` in a `kind: prototype` project); `runtime/tests/test_issues_migrate.py` `Migrate.test_only_the_forge_fields_reach_sdd_json` (the shim's view is never written back). The refusal message of C5 has no automated test yet: run `sio issues list` in a prototype and check the error names `vio`.
