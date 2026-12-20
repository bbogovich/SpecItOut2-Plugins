---
id: R-VAULT-026
title: Health and inspection commands
status: active
version: 0.10.0
rev: 1
page: VAULT.1
slot: reqs
order: 26
source: [F-VAULT-9]
constrained_by: [A-VAULT-1, A-VAULT-3]
reverse_engineered: true
hash: 5c55d5372b6d
pins: [specification@0.7.1]
refs: [R-VAULT-029]
---

C1: `sio-vault stats` MUST return `nodes`, `edges`, `typed_edges`, `distinct_tags`, `areas` (the 15 largest), `by_type`, `by_status`, `dangling_links`, `last_indexed` and `vault`.
C2: `sio-vault doctor` MUST return `edge_typing` (total, typed and typed percentage), `missing_type_field`, the index `issues` by kind, samples of dangling links and invalid relations, `orphans`, `inbox_without_project`, `without_keywords` (daily logs excepted), `notes_needing_link_curation` (notes with three or more untyped links) and the known relations and groups, each list at most `--limit` (default 20).
C3: `sio-vault session-check` MUST return today's local `date`, how many notes outside the daily folder were updated today (`captured`), whether today's daily note exists (`logged`) and was updated no earlier than the newest of them (`caught_up`), and `ok` when something was captured and the log is caught up.
C4: `sio-vault tree` MUST return every indexed note's path, title and type grouped by folder, mark each note under a read-only prefix, and leave out the configured excluded folders.
C5: `sio-vault schema` MUST return the index database's tables with their columns, indexes and row counts.
C6: `sio-vault sql "<statement>" [--limit N]` MUST run one statement on a read-only connection with `query_only` set, and return `columns`, `rows`, `count`, `truncated` and `elapsed_ms`, with at most `--limit` rows (default 200).
C7: `sql` MUST refuse, before executing it, anything but a single `SELECT`, `WITH`, `VALUES`, `EXPLAIN` or `PRAGMA` query: a second statement, a write or schema keyword outside string literals and comments, `ATTACH`, and a `PRAGMA` assignment.
C8: `sio-vault vocab` MUST print the relations with their weight, inverse and group, the groups and the note types, and `sio-vault config` the effective configuration (R-VAULT-029).
C9: `doctor` MUST list `unchained_series`: notes of the same type whose titles differ only in a date or a number and that no `supersedes` or `extends` link joins to the next.
