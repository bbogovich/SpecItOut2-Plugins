---
id: R-DOCS-007
title: Replaying history
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 7
hash: a8e9e62b285d
source: [F-DOCS-2]
constrained_by: [A-DOCS-2]
requires: [R-DOCS-006]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: Replay MUST start from the state in `base.md` and apply each `CR-<n>.md` in number order; an item without `base.md` and without records replays to its current state.
C2: Replay MUST fail with `<ID>: change records exist but base.md is missing` when an item has records but no `base.md`.
C3: Applying a record MUST fail unless the state's content hash equals the record's `from`, and unless the resulting hash equals its `to`.
C4: Applying a `replace`, `edit` or `delete` operation MUST fail when the clause is absent or its text differs from the operation's old text, and an `insert` MUST fail when the label is already present.
C5: An `insert after` naming an absent label MUST insert the clause at the end.
C6: Applying a file diff MUST fail with `patch context mismatch at line <n>` when a context or removed line differs from the file.
