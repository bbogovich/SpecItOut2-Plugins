**Context.** The vault index is a rebuildable cache read by many short-lived processes at once, and the
client keeps to the standard library.

**Decision.** SQLite with FTS5 by default; PostgreSQL as an option for a developer who prefers a server.

**Consequences.** Concurrent readers during writes, no dependency to install, and two full-text dialects
behind one `Db` interface.

Migrated from ADR-1 of the earlier specification (SRC-17), extended with the PostgreSQL option.
