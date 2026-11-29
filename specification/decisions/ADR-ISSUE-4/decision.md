---
id: ADR-ISSUE-4
title: Migration keeps every number or refuses
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: decisions
hash: d81e5449c30e
order: 4
reverse_engineered: true
---

D1: Migrating a local store onto a forge keeps every issue number, or refuses and changes nothing.
O1: rejected: renumbering issues on migration — every `#n` in commits, comments and documents would point at the wrong issue.
C1: The target repository must have used no number, or only numbers this migration used, in order (R-ISSUE-028.C4).
