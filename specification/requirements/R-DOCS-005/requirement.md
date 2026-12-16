---
id: R-DOCS-005
title: Drafting and recording a change
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 5
hash: 9227e44bfe9a
source: [F-DOCS-2]
constrained_by: [A-DOCS-1]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `draft ID` MUST write the item's current state into `<item>/.draft/` and print that folder, and MUST stop with `<ID> already has a draft in <folder>` when one exists.
C2: `record ID --kind K --summary S` MUST accept only the kinds `additive`, `revision`, `correction`, `clarification`, `editorial` and `retire`, and MUST refuse `additive` in any tier not named `definition` with `--kind additive is for definition items only (change-control); use revision`.
C3: `record` MUST stop with `<ID>: no draft — run sio-docs draft <ID> and edit <folder>` when the item has no draft.
C4: `record` MUST stop with `<ID>: the draft changes nothing` when the draft's content hash equals the item's.
C5: On an item's first record, `record` MUST write `base.md`: the item's state before the change as the primary file followed, for each tracked file in path order, by a line `<!-- file: <path> -->` and the file's text, with `<!-- no newline -->` after a text lacking a final line feed.
C6: `record` MUST write `CR-<n>.md`, n being the number of existing records plus one, with the head keys `kind`, `version: pending`, `date` (from `--date`, default today), `issue` (only with `--issue`), `summary` and `pins` (only when the tier has upstream tiers).
C7: `record` MUST then set the item's `rev` to n, `version` to `pending`, its `pins` as recorded, `refs` and `hash`, keep its `id`, delete the tracked files the draft removed, write the new state and delete `.draft/`.
