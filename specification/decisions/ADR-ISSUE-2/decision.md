---
id: ADR-ISSUE-2
title: The index is a rebuildable cache that never fails a write
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: decisions
hash: d8cd6c1b509f
order: 2
reverse_engineered: true
---

D1: The SQLite index is a cache rebuildable from the branches, and a failure to update it never fails a committed write.
O1: rejected: the database as a store — losing it would lose history, and the branch and the database could disagree.
C1: A committed write whose index update fails marks the project for reindexing and reports the committed state (R-ISSUE-023.C8).
