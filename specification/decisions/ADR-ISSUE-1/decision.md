---
id: ADR-ISSUE-1
title: The issues branch is authoritative; the forge is synchronised with it
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: decisions
hash: e99066da5270
order: 1
reverse_engineered: true
---

D1: The `issues` branch is the authoritative record for every backend, and a forge is kept in step with it by two-way sync.
O1: rejected: the forge as the record, with the branch as a cache — a forge edit could then skip every client gate, and a forge outage would stop all writes.
C1: Every write except creation lands on the branch first and may be pending (R-ISSUE-026).
C2: Sync must check forge changes against the client's rules and refuse what fails (R-ISSUE-025).
