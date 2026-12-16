---
id: R-DOCS-018
title: Upstream tiers and pins
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 18
hash: cc3315a59a8b
source: [F-DOCS-7]
constrained_by: [A-DOCS-4]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: The tier graph MUST read a tier's `upstream` list: a string names another tier of the same project, read in place; an object `{"tier": T, "repository": P, "name": N}` names tier T of the project at P (relative to the root), read there and skipped when P has no `.specitout/docs.json`, a T of `specification` being read as the tier `spec`.
C2: The tier graph MUST index an upstream item by its bare ID, or as `<N>:<ID>` when two upstream tiers have the same tier name and the tier has a name, and MUST always accept `<N>:<ID>` for a named tier.
C3: The tier graph MUST also find a renamed upstream item by each ID in its `aliases`.
C4: An item's pins MUST be `<tier>@<version>` for each upstream tier, the version being that tier's `VERSION` (0.0.0 without one).
C5: `record` MUST write the current pins on the record and the item (R-DOCS-005.C6), and a first release MUST pin a new item that has none (R-DOCS-008.C4).
