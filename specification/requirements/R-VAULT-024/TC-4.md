---
id: TC-4
title: Publishing never hurts the command
verifies: [C6, C7, C8]
---

`runtime/tests/test_vault_telemetry.py` `PublishTests.test_nothing_listening_is_a_non_event`,
`test_disabled_missing_malformed_are_inert`, `test_live_receiver_gets_well_formed_event`,
`CliUnaffectedByAbsentAppTests.test_no_receiver` and `test_end_to_end_real_run_reaches_real_receiver`;
`runtime/tests/test_vault_logs.py` `TestNeverBreaksTheCommand.test_unwritable_log_dir_leaves_exit_code_and_stdout_unchanged`
and `test_log_dir_that_is_a_file`; `runtime/tests/test_vault_serve_telemetry.py` `ServeTelemetryTests.test_served_context_publishes`.
