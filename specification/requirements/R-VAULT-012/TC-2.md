---
id: TC-2
title: Sections and raw text
verifies: [C3, C4]
---

`runtime/tests/test_vault_inspection_edit.py` `EditTest.test_read_raw_returns_the_hash_edit_checks`. C3: `read <note>
--section "Fix"` returns text starting `## Fix` and stopping before the next `##`; `--section "Nope"` exits 2
with `Section "Nope" not found` (No automated test yet.).
