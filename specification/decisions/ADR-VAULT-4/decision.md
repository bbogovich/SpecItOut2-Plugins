---
id: ADR-VAULT-4
title: The query log lives apart from the index
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: decisions
order: 4
constrains: [A-VAULT-6]
reverse_engineered: true
hash: 105cdd47cc70
---

D1: Query transactions, feedback, reads and captures are kept in their own SQLite database (`~/.specitout/vault-log.sqlite`), apart from the index and from the daily event logs.
O1: rejected: tables in the index — a rebuild, a deleted index or a recreated database container would lose them
O2: rejected: `query_feedback` lines in the daily event log — lost after the retention window and costly to join
C1: consequence: feedback survives index rebuilds and store changes, whichever store holds the index.
C2: consequence: two records of one query exist (the event line and the transaction), joined by `queryId`.
