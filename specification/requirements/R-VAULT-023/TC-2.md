---
id: TC-2
title: Disabled logging
verifies: [C3]
---

`runtime/tests/test_vault_logs.py` `TestWrite.test_logging_can_be_disabled` and `TestNeverBreaksTheCommand.test_unwritable_log_dir_leaves_exit_code_and_stdout_unchanged`
(the event log); for the query log, with `VG_LOG_ENABLED=0` a `context` run leaves the `queries` table's row
count unchanged (No automated test yet. for that check).
