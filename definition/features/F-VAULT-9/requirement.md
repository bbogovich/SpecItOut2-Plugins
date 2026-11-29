---
id: F-VAULT-9
title: Graph health and inspection
status: active
version: 0.2.0
rev: 0
page: FEAT.VAULT
slot: features
order: 9
source: [SRC-13, SRC-17]
reverse_engineered: true
hash: a6a06bc7d02e
---

G1: The developer and agents need to see what the index holds and what is wrong with the graph, without changing anything.
C1: `sio-vault stats` gives counts of notes, links, typed links and tags, notes by area, type and status, dangling links and the last index time.
C2: `sio-vault doctor` lists notes needing link curation, orphans, index issues (dangling, invalid and legacy relations), inbox notes without a project and notes without keywords.
C3: `sio-vault session-check` says whether today's work was captured and logged.
C4: `sio-vault tree`, `schema` and `sql` show the vault's folders, the index tables, and the result of one read-only SQL statement.
C5: `sio-vault config` prints the effective configuration, and `config --init` writes the canonical configuration file.
AC1: `sio-vault sql "DELETE FROM nodes"` returns an error and the row count is unchanged.
AC2: `sio-vault tree` omits excluded folders and marks read-only notes.
