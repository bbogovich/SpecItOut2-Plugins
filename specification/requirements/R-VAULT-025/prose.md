The static graph cannot say which links mislead real queries; the logs can, because they record how every
expanded note was reached. App replays are left out by default: they are not agent retrieval.

Migrated from R-VAULT-022, R-VAULT-023, R-VAULT-037 and R-VAULT-047 of the earlier specification (SRC-17).
As built, the similar band is per model, and the curator's effectiveness analysis reads the query log rather
than `query_feedback` log lines.
