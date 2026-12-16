---
id: R-DOCS-020
title: Repinning
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 20
hash: b37f2195c8a2
source: [F-DOCS-7]
constrained_by: [A-DOCS-4]
requires: [R-DOCS-019]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `repin ID` MUST set the item's `pins` to the current versions of its upstream tiers and of its own tier, keeping its other pins and sorting them by tier, write no change record, and print `{"item": "<ID>", "pins": [...]}`.
C2: `repin ID --tier T` MUST update only T's pin, and stop with `<ID>: <T> is neither its tier (<tier>) nor upstream of it` when T is neither.
C3: `repin --all [--tier T]` MUST repin every item of the tier (or of every tier) that has a suspect citation, and print `{"repinned": [<IDs>], "count": <n>}`.
C4: `repin` MUST stop with `repin: give an ID or --all, not both` when given both, and `repin: give an item ID, or --all` when given neither.
