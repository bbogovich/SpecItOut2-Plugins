---
id: ADR-DOCS-3
title: A new item is new at its first release
status: active
version: 0.2.0
rev: 0
page: ARCH.DOCS
slot: decisions
order: 3
hash: 0d8ec227169c
reverse_engineered: true
---

D1: The first release of an item drops the `base.md` and change records recorded while it was pending.
O1: rejected: keeping the pre-release records — a record cannot express the release's status change from draft to active, so the chain would never replay to the released item.
C1: Items released with such records by an older tool fail the check with drift; `collapse` repairs them.
