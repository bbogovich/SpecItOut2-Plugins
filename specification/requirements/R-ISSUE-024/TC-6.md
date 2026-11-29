---
id: TC-6
title: Phases, scope and report
verifies: [C11, C13, C14]
---

`runtime/tests/test_issues_sync.py` `TestCommandLine.test_status_and_pull_only` checks the report's counts. The phase order, the sync lock and `missing_on_forge` have no automated test yet: run two `sio issues sync` at once — the second waits, then reports normally; a branch issue absent on the forge appears under `missing_on_forge`; `queue.md` and `notes/` never reach the forge.
