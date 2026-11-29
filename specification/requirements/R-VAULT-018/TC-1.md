---
id: TC-1
title: Direct writes are refused
verifies: [C1, C2]
---

`runtime/tests/test_vault_capture.py` `CaptureTest.test_a_read_only_area_is_never_written`; `runtime/tests/test_vault_inspection_edit.py`
`EditTest.test_a_read_only_note_is_refused`; `runtime/tests/test_vault_meta_links.py` `LinkTest.test_unlink_refuses_a_read_only_note`
and `MetaTest.test_refusals_write_nothing`.
