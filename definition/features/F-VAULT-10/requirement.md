---
id: F-VAULT-10
title: A choice of index store, a local API and a watcher
status: active
version: 0.2.0
rev: 0
page: FEAT.VAULT
slot: features
order: 10
source: [SRC-13, SRC-17]
reverse_engineered: true
hash: bcf925ffc09d
---

G1: The index must need nothing running by default, be able to live in a database server when the developer prefers, and serve the desktop app the same reads over HTTP.
C1: The index is a SQLite file by default; `"store": {"kind": "postgres", …}` puts it in PostgreSQL with pgvector, set up from the `SIO-Vault/templates/vault-postgres` Docker template.
C2: `sio-vault serve` offers the reads and the writes on a loopback HTTP API, port 4720 by default.
C3: `sio-vault watch` re-indexes notes as they change.
AC1: With the PostgreSQL store configured and its server down, a command fails with an error naming how to start it or switch back to SQLite.
AC2: `GET /health` on a running `serve` answers `{"ok": true, …}`.
