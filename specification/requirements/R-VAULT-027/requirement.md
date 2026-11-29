---
id: R-VAULT-027
title: "The index store: SQLite or PostgreSQL"
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 27
source: [F-VAULT-10]
constrained_by: [A-VAULT-2]
decisions: [ADR-VAULT-1]
reverse_engineered: true
hash: c45cd62c3689
---

C1: By default the index MUST be one SQLite file at `db` (default `~/.specitout/vault-graph.sqlite`), opened in WAL mode with `synchronous = NORMAL`, foreign keys on and a 5-second busy timeout, and read commands MUST open it read-only.
C2: The index MUST hold the tables `nodes`, `edges`, `tags`, `keywords`, `projects`, `issues` and `meta`, the full-text table `node_fts` (path, title, tags, headings, body), and `chunks` and `note_vectors`.
C3: `"store": {"kind": "postgres", …}` (connection keys `host`, `port`, `database`, `user`, `passwordFile`, defaults `127.0.0.1`, 5433, `vault`, `vault`) or `VG_STORE=postgres` MUST put the same tables in PostgreSQL with pgvector, reached through the standard-library client `pgwire.py` (SCRAM-SHA-256, md5 or cleartext authentication); an explicit `--db` or `VG_DB` MUST always mean SQLite.
C4: The PostgreSQL password MUST be read from `store.password`, else the file `store.passwordFile`, else `VG_PG_PASSWORD`.
C5: When PostgreSQL does not answer, a command MUST fail with `Vault store unavailable: PostgreSQL at <host>:<port> did not answer (…)`, naming `docker compose up -d` in the instance folder or `store.kind` `"sqlite"`, and MUST NOT fall back to another index.
C6: With PostgreSQL, full-text search MUST use a `tsvector` of the `simple` configuration, re-rank a window of 400 rows by BM25 and put notes holding every literal token verbatim first (`VG_PG_IDF=0`, `VG_PG_TRGM=0` and `VG_PG_WINDOW=N` change this), and vector search MUST use HNSW indexes unless `store.vectorIndex` is `exact`.
C7: `SIO-Vault/templates/vault-postgres/setup.sh` MUST create the password file `secrets/postgres_password` (mode 600) once, start the `pgvector/pgvector:pg17` container pinned by digest and bound to 127.0.0.1 (`VAULT_DB_PORT`, default 5433), wait until it is healthy, and print the `store` block to add to the configuration.
