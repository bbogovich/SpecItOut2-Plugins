---
id: TC-1
title: One JSON object per command
verifies: [C1, C2, C6]
---

`runtime/tests/test_vault_retrieval.py` `CLIContractTest.test_a_query_prints_one_json_object_and_nothing_else`,
`test_every_read_command_answers_with_json`, `test_an_unknown_command_fails_loudly_rather_than_silently` and
`test_a_missing_note_is_reported_not_crashed`; `runtime/tests/test_vault_inspection_edit.py`
`IndexMisconfiguredTest.test_a_missing_vault_directory_is_an_error_not_an_emptied_index` (exit 2 with
`error`).
