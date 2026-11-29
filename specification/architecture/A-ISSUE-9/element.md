---
id: A-ISSUE-9
title: Two-way sync engine
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: elements
hash: b183cfbed0b0
realizes: [F-ISSUE-6]
level: module
order: 9
reverse_engineered: true
---

P1: provides: `sync_issues` (phases fetch, merge, push, record), `reconcile`, `gate`, `Gatekeeper`, `merge_comments`, `prepare_write`, `mark_written`, `sync_lock`, `summarise` (`runtime/specitout/issues/sync.py`)
P2: provides: metadata comments — `render_metadata`, `parse_metadata`, `MARKER`
U1: uses A-ISSUE-8 — forge reads and writes
U2: uses A-ISSUE-3 — the rules a forge change must pass
U3: uses A-ISSUE-4 — locked merges and commits
D1: owns: the `baseline`, `pending` and `conflicts` keys of a forge-backed issue file
K1: Sync MUST make no network call while holding the store's write lock.
