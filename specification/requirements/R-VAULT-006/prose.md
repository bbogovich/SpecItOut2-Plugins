Keywords are a narrower vocabulary than tags, chosen to scope a query, so they filter before ranking rather
than boost. A scoped miss is as likely a wrong scope as a vault gap, so an unknown scope is an error that
names the nearest ones, and it is still logged for curation.

Migrated from R-VAULT-006 of the earlier specification (SRC-17); the project scope is new.

A project id used as a keyword silently narrowed a query to the few notes that carry it as a keyword (VP-26).
