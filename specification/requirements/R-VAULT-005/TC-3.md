---
id: TC-3
title: Failures and a misconfigured vault
verifies: [C5, C6]
---

`runtime/tests/test_vault_indexer.py` `IndexerTest.test_a_note_with_broken_frontmatter_is_indexed_not_fatal`;
`runtime/tests/test_vault_inspection_edit.py` `IndexMisconfiguredTest.test_a_missing_vault_directory_is_an_error_not_an_emptied_index`.
