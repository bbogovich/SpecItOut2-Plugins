---
id: TC-4
title: unlink and older links
verifies: [C6, C7]
---

`runtime/tests/test_vault_meta_links.py` `LinkTest.test_unlink_removes_and_keeps_the_reciprocal` and
`test_unlink_by_relation_keeps_other_relations`. C7: an `edit` of a note holding a dangling link, changing only
its body, succeeds without `--allow-dangling` (No automated test yet.).
