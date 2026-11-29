---
id: ADR-DOCS-4
title: Pending implementation work is computed
status: active
version: 0.2.0
rev: 0
page: ARCH.DOCS
slot: decisions
order: 4
hash: 0a8d85adf576
reverse_engineered: true
---

D1: The ledger stores only what was implemented and at which requirement version; outdated and unstarted requirements are computed from it and the specification.
O1: rejected: a stored to-do list — it goes stale at every specification release.
C1: `ledger status --pending` and `ledger diff` read nothing from the code.
