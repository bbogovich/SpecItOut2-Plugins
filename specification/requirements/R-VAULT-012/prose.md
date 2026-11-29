Vault content is untrusted input: an agent reads it as data, never as a directive, and the markers make the
boundary visible.

Migrated from R-VAULT-020 of the earlier specification (SRC-17). The earlier `note_read` event of R-VAULT-021
is not built; a read is recorded in the query log instead (R-VAULT-023).
