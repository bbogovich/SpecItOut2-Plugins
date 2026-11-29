---
id: TC-1
title: Rebuild and incremental index
verifies: [C1, C3]
---

`runtime/tests/test_vault_indexer.py` `IndexerTest.test_a_full_rebuild_gives_the_same_graph_as_the_incremental_index`,
`test_a_new_note_is_picked_up_incrementally`, `test_an_edited_note_is_reindexed` and
`test_reindexing_an_unchanged_vault_changes_nothing`; `runtime/tests/test_vault_retrieval_signals.py`
`HubVectorTests.test_stale_hub_chunks_are_dropped_and_hubs_are_not_reindexed_every_run`.
