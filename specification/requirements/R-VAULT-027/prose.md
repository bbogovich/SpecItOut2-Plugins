SQLite needs nothing running and ships with Python; PostgreSQL is offered for a developer who prefers a
server, through the same `Db` interface and a client written on the standard library (ADR-VAULT-1).

Migrated from ADR-1 and the earlier A-VAULT-2 (SQLite + FTS5 in WAL mode) of the earlier specification
(SRC-17); the PostgreSQL store is new.
