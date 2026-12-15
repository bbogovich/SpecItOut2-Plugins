---
id: A-DOCS-2
title: Item engine
status: active
version: 0.2.0
rev: 0
page: ARCH.DOCS
slot: elements
order: 2
hash: 32140fa582e6
realizes: [F-DOCS-1, F-DOCS-2]
level: module
reverse_engineered: true
---

P1: provides: `parse_fm`, `dump_fm`, `parse_clauses`, `dump_clauses`, `State`, `Item` and `state_hash`
P2: provides: `clause_ops`, `make_cr`, `apply_cr`, `replay` and `state_at` (an item as of a version)
P3: provides: `load_project`, `load_tier`, `find_item` and `tracked_files`
K1: Applying a change record MUST verify its base and result hashes and every removed line.
D1: owns: item folders, `base.md` and `CR-<n>.md` files (M-DOCS-1, M-DOCS-2)
<!-- file: prose.md -->
The format itself: how an item is read, hashed, changed and replayed.
