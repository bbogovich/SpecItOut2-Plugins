---
id: ADR-DOCS-2
title: Changes keyed by clause label and checked by hash
status: active
version: 0.2.0
rev: 0
page: ARCH.DOCS
slot: decisions
order: 2
hash: 6228e906a67c
reverse_engineered: true
---

D1: A change record addresses clauses by label and records the content hash it applies to and the one it produces; applying it checks both hashes and every removed line.
O1: rejected: line-numbered patches of the clause file — they break when clauses move and do not say which obligation changed.
O2: rejected: git history as the record — not readable item by item, and lost when a tier moves to another repository.
C1: A record written against another state is refused rather than misapplied.
C2: `changes` and `ledger diff` state exactly which clauses changed between two versions.
