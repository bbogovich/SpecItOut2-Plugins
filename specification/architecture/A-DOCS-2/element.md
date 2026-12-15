---
id: A-DOCS-2
title: Item engine
status: active
version: 0.5.3
rev: 1
page: ARCH.DOCS
slot: elements
order: 2
hash: 89ec4a7f2c5a
realizes: [F-DOCS-1, F-DOCS-2]
level: module
reverse_engineered: true
refs: [M-DOCS-1, M-DOCS-2]
---

P1: provides, in `shared/lib/sio_items.py`: `parse_fm`, `dump_fm`, `parse_clauses`, `dump_clauses`, `State`, `Item` and `state_hash`
P2: provides: `clause_ops`, `make_cr` and `apply_cr` (`shared/lib/sio_changes.py`), `replay` and `state_at` (an item as of a version; `shared/lib/sio_tiers.py`)
P3: provides, in `shared/lib/sio_tiers.py`: `load_project`, `load_tier`, `find_item`; and `tracked_files` (`sio_items.py`)
K1: Applying a change record MUST verify its base and result hashes and every removed line.
D1: owns: item folders, `base.md` and `CR-<n>.md` files (M-DOCS-1, M-DOCS-2)
