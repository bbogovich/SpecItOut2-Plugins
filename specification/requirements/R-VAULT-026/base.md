---
id: R-VAULT-026
title: Health and inspection commands
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 26
source: [F-VAULT-9]
constrained_by: [A-VAULT-1, A-VAULT-3]
reverse_engineered: true
hash: 0f01ec6482f4
pins: [specification@0.7.1]
---

C1: `sio-vault stats` MUST return `nodes`, `edges`, `typed_edges`, `distinct_tags`, `areas` (the 15 largest), `by_type`, `by_status`, `dangling_links`, `last_indexed` and `vault`.
C2: `sio-vault doctor` MUST return `edge_typing` (total, typed and typed percentage), `missing_type_field`, the index `issues` by kind, samples of dangling links and invalid relations, `orphans`, `inbox_without_project`, `without_keywords` (daily logs excepted), `notes_needing_link_curation` (notes with three or more untyped links) and the known relations and groups, each list at most `--limit` (default 20).
C3: `sio-vault session-check` MUST return today's local `date`, how many notes outside the daily folder were updated today (`captured`), whether today's daily note exists (`logged`) and was updated no earlier than the newest of them (`caught_up`), and `ok` when something was captured and the log is caught up.
C4: `sio-vault tree` MUST return every indexed note's path, title and type grouped by folder, mark each note under a read-only prefix, and leave out the configured excluded folders.
C5: `sio-vault schema` MUST return the index database's tables with their columns, indexes and row counts.
C6: `sio-vault sql "<statement>" [--limit N]` MUST run one statement on a read-only connection with `query_only` set, and return `columns`, `rows`, `count`, `truncated` and `elapsed_ms`, with at most `--limit` rows (default 200).
C7: `sql` MUST refuse, before executing it, anything but a single `SELECT`, `WITH`, `VALUES`, `EXPLAIN` or `PRAGMA` query: a second statement, a write or schema keyword outside string literals and comments, `ATTACH`, and a `PRAGMA` assignment.
C8: `sio-vault vocab` MUST print the relations with their weight, inverse and group, the groups and the note types, and `sio-vault config` the effective configuration (R-VAULT-029).
<!-- file: TC-1.md -->
---
id: TC-1
title: stats and doctor
verifies: [C1, C2]
---

`runtime/tests/test_vault_indexer.py` `IndexerTest.test_stats_counts_what_the_index_holds`;
`runtime/tests/test_vault_assessment_2026_11_25.py` `ScopeTests.test_doctor_lists_notes_without_keywords`;
`runtime/tests/test_vault_projects.py` `ProjectTests.test_doctor_lists_inbox_notes_without_project`.
<!-- file: TC-2.md -->
---
id: TC-2
title: session-check, vocab and config
verifies: [C3, C8]
---

After a capture today and no daily log, `sio-vault session-check` returns `captured: 1, logged: false, ok:
false`; after `sio-vault log`, `caught_up: true, ok: true`. `sio-vault vocab` lists `depends-on` with weight 1.0
and inverse `required-by`. No automated test yet.
<!-- file: TC-3.md -->
---
id: TC-3
title: tree, schema and sql
verifies: [C4, C5, C6, C7]
---

`runtime/tests/test_vault_inspection_edit.py` `TreeTest.test_tree_groups_notes_by_folder_and_omits_excluded_folders`,
`test_tree_marks_read_only_notes`, `SchemaSqlTest.test_schema_lists_tables_with_columns_indexes_and_counts`,
`test_a_select_returns_columns_and_rows`, `test_rows_beyond_the_limit_are_truncated_and_say_so`,
`test_writes_schema_changes_attach_and_pragma_assignments_are_refused` and `test_a_keyword_inside_a_string_is_not_a_write`.
<!-- file: prose.md -->
Health and inspection are read-only. `sql` checks the statement before running it and runs it on a read-only
connection, so a gap in either check is covered by the other.

Migrated from R-VAULT-035 and R-VAULT-036 of the earlier specification (SRC-17).
