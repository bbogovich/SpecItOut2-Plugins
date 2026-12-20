The index is a cache with a schema: deleting it loses nothing. Incremental runs compare the file's
modification time first and its content hash second, so a touched but unchanged file costs one hash.

Migrated from R-VAULT-005 of the earlier specification (SRC-17), with the WAL and rebuild constraints of the
earlier A-VAULT-2.

Agents asked the vault what had been proposed or measured and found nothing, because the ledger and the assessments lived outside it (VP-30).
