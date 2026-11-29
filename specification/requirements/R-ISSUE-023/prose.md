The index exists for context economy: agents ask for summaries and filters instead of reading files. It is
never a source of truth (ADR-ISSUE-2), so losing it costs a resync, not history. The desktop app watches the
database file, which is why reads must not write it.

Migrated from the index clauses of R-ISSUE-006 and the client side of R-ISSUE-023 of the earlier specification (SRC-17).
