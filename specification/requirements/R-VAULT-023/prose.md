Only the agent that used a query's results can say which were useful, and only against what it was actually
trying to find out, which is why feedback asks for the question. The tables outlive the index: a rebuild, a
deleted index or a recreated database container never loses them (ADR-VAULT-4).

Migrated from R-VAULT-040 and R-VAULT-041 of the earlier specification (SRC-17). As built, ids and feedback
live in the query-log database, not in `query_feedback` lines of the daily log, and `vg serve` assigns no id.

A query scoped with `--project` used to show an empty keyword, so a miss caused by the project scope looked unscoped (VP-42).
