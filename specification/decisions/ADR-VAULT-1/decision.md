---
id: ADR-VAULT-1
title: The vault index is SQLite with FTS5, from the standard library
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: decisions
order: 1
constrains: [A-VAULT-2, A-VAULT-1]
reverse_engineered: true
hash: 2e2112913a8a
---

D1: The vault index is SQLite with FTS5, used through the standard-library `sqlite3` module, in WAL mode.
D2: PostgreSQL with pgvector is an optional store behind the same interface, reached by a standard-library protocol client.
O1: rejected: a graph database (Neo4j, Kuzu) — a server or native dependency for a single-user, rebuildable cache
O2: rejected: an in-memory index rebuilt per command — about 2 s per call at a few thousand notes
O3: rejected: a third-party PostgreSQL driver — a dependency the client otherwise avoids
C1: consequence: nothing to install by default; full-text ranking comes from FTS5 bm25; graph traversal is written in Python over the edge table.
C2: consequence: the PostgreSQL store needs its own full-text ranking (`tsvector` with a BM25 re-rank), because `ts_rank` has no inverse document frequency.
