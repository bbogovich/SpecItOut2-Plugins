---
id: TC-1
title: Front matter and typed links
verifies: [C1, C2, C5]
---

`runtime/tests/test_vault_indexer.py` `IndexerTest.test_every_note_is_indexed_with_its_frontmatter` and
`test_a_typed_link_is_indexed_with_its_relation_and_weight`; `runtime/tests/test_vault_keywords.py`
`ExtractKeywordsTests.test_forms`. The `priority` mapping and the 0.3 fallback have no test of their own: a
link with `priority: 3` and none with `weight: x` index at 0.6 and 0.3.
