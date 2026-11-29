---
id: M-DOCS-2
title: Change record
status: active
version: 0.2.0
rev: 0
page: ARCH.DOCS
slot: entities
order: 2
hash: c19e80d0df85
reverse_engineered: true
---

F1: id: string · key — `<ID>.CR-<n>`
F2: target: string — the item's ID
F3: kind: enum — `additive`, `revision`, `correction`, `clarification`, `editorial` or `retire`
F4: version: string — `pending` until a release stamps it
F5: date: date — when it was recorded
F6: issue: string — the issue, when given
F7: summary: string — one line
F8: pins: list — the upstream pins when it was recorded
F9: renamed: string — the former ID, on a rename record
F10: from: string — the content hash it applies to
F11: to: string — the content hash it produces
F12: clauses: text — the `## Clauses` operations
F13: files: text — the `## Files` unified diffs
R1: release: → M-DOCS-3 (0..1) — the change set of its version
I1: A change record MUST apply only to a state whose hash is `from`, and MUST produce `to`.
