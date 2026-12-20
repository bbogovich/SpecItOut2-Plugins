---
id: R-VAULT-005
title: The index is derived, and incremental
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 5
source: [F-VAULT-2]
constrained_by: [A-VAULT-2]
requires: [R-VAULT-004]
reverse_engineered: true
hash: a1c128653fa7
---

C1: The notes MUST be the only source of truth: `sio-vault index --full` MUST rebuild every row of the index from them.
C2: `sio-vault index` MUST index every `.md` file under the vault, skipping entries whose name starts with `.` and the configured `ignoreDirs`, and following no symbolic link.
C3: An incremental index MUST skip a note whose modification time is unchanged, and MUST NOT re-index a note whose content hash is unchanged, unless the note has no chunk rows and is not a hub.
C4: A whole-vault pass MUST remove from the index every note no longer on disk; `--paths P[,P]`, and the targeted index of a write command, MUST index only the named notes and remove nothing.
C5: A note that fails to index MUST be reported as `WARN <path>: <error>` on stderr and MUST NOT stop the index.
C6: `sio-vault index` MUST refuse a configured vault that is not a directory with the error `Vault not found: <path> is not a directory. …`, instead of indexing nothing.
C7: The result MUST report `indexed`, `skipped`, `removed`, `edges`, `annotated_edges`, `dangling`, `invalid_rel`, `legacy_rel`, `vectors`, `elapsed_ms`, `vault` and `db`, and the index MUST record `last_indexed` and `vault_path` in its meta (and `last_full_index` after a full pass).
C8: A whole-vault index MUST run as a full pass when the index has not yet derived keywords from vocabulary tags, and when the enrichment key file in use differs from the one the index recorded.
C9: The index schema MUST change only by additive migration, and a reader that opens an index with an older `schema_version` MUST migrate it once.
C10: A note larger than `maxFtsBytes` (default 524,288) MUST have its body cut to that many characters in the full-text index only.
<!-- file: TC-1.md -->
---
id: TC-1
title: Rebuild and incremental index
verifies: [C1, C3]
---

`runtime/tests/test_vault_indexer.py` `IndexerTest.test_a_full_rebuild_gives_the_same_graph_as_the_incremental_index`,
`test_a_new_note_is_picked_up_incrementally`, `test_an_edited_note_is_reindexed` and
`test_reindexing_an_unchanged_vault_changes_nothing`; `runtime/tests/test_vault_retrieval_signals.py`
`HubVectorTests.test_stale_hub_chunks_are_dropped_and_hubs_are_not_reindexed_every_run`.
<!-- file: TC-2.md -->
---
id: TC-2
title: What is indexed and removed
verifies: [C2, C4]
---

`runtime/tests/test_vault_indexer.py` `IndexerTest.test_a_file_that_is_not_markdown_is_ignored`,
`test_a_deleted_note_leaves_the_index` and `test_a_deletion_batched_with_an_edit_is_still_noticed`.
<!-- file: TC-3.md -->
---
id: TC-3
title: Failures and a misconfigured vault
verifies: [C5, C6]
---

`runtime/tests/test_vault_indexer.py` `IndexerTest.test_a_note_with_broken_frontmatter_is_indexed_not_fatal`;
`runtime/tests/test_vault_inspection_edit.py` `IndexMisconfiguredTest.test_a_missing_vault_directory_is_an_error_not_an_emptied_index`.
<!-- file: TC-4.md -->
---
id: TC-4
title: Result, meta, forced passes and migration
verifies: [C7, C8, C9, C10]
---

`runtime/tests/test_vault_indexer.py` `IndexerTest.test_stats_counts_what_the_index_holds`; `runtime/tests/test_vault_enrich.py`
`TestEnrich.test_whole_vault_index_with_keys_records_them_and_chunks_carry_them`; `runtime/tests/test_vault_projects.py`
`ProjectTests.test_migration_fills_projects_for_an_older_index`. The `maxFtsBytes` cut has no test: a note of
600 KiB whose last word is unique is not found by `search` on that word. No automated test yet. for C10.
<!-- file: prose.md -->
The index is a cache with a schema: deleting it loses nothing. Incremental runs compare the file's
modification time first and its content hash second, so a touched but unchanged file costs one hash.

Migrated from R-VAULT-005 of the earlier specification (SRC-17), with the WAL and rebuild constraints of the
earlier A-VAULT-2.
