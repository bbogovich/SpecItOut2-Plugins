Health and inspection are read-only. `sql` checks the statement before running it and runs it on a read-only
connection, so a gap in either check is covered by the other.

Migrated from R-VAULT-035 and R-VAULT-036 of the earlier specification (SRC-17).
