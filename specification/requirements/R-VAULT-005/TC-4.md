---
id: TC-4
title: Result, meta, forced passes and migration
verifies: [C7, C8, C9, C10]
---

`runtime/tests/test_vault_indexer.py` `IndexerTest.test_stats_counts_what_the_index_holds`; `runtime/tests/test_vault_enrich.py`
`TestEnrich.test_whole_vault_index_with_keys_records_them_and_chunks_carry_them`; `runtime/tests/test_vault_projects.py`
`ProjectTests.test_migration_fills_projects_for_an_older_index`. The inventory trigger of C8: `runtime/tests/test_vault_capture_metadata.py`
`CaptureMetadataTests.test_an_inventory_change_rederives_projects_on_the_next_index`. The `maxFtsBytes` cut has no test: a note of
600 KiB whose last word is unique is not found by `search` on that word. No automated test yet. for C10.
