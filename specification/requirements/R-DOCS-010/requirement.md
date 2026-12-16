---
id: R-DOCS-010
title: Collapsing a pre-release history
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 10
hash: a06e17945a5a
source: [F-DOCS-3]
constrained_by: [A-DOCS-1]
requires: [R-DOCS-007]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `collapse ID` MUST stop with `<ID>: nothing to collapse — …` unless the item has change records and its `base.md` holds `version: pending`.
C2: `collapse` MUST refuse an item whose records carry more than one version, or one version that is neither `pending` nor the item's own version.
C3: `collapse` MUST refuse when replay fails, and when the replayed state with the item's current status differs from the current files, stopping with `… edited without a change record; not collapsing`.
C4: Otherwise `collapse` MUST delete `base.md` and the records, set `rev: 0`, recompute the hash and print `<ID>: removed base.md and <n> change record(s); new at <version>`.
C5: `check` MUST append ` — recorded before its first release; sio-docs collapse <ID> repairs it` to the drift problem of an item whose `base.md` holds its pending state and whose version is not `pending`.
