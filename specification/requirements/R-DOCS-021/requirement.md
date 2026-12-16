---
id: R-DOCS-021
title: Renaming an item
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 21
hash: f3a2eac05032
source: [F-DOCS-8]
constrained_by: [A-DOCS-1]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `rename OLD NEW` MUST stop with `<NEW> is not a valid item ID` when NEW does not match the tier's `id_pattern`, `<NEW> is already an item's ID or alias` when it is, and `… a rename keeps the kind prefix (<prefix>-)` when NEW has another kind prefix than OLD.
C2: `rename` MUST refuse a NEW whose area code is not in the tier's `areas.md`, and refuse while any item of the tier has an open draft (`a draft is open in this tier; record or discard it first`).
C3: `rename` MUST rename the item's folder, add OLD to its `aliases`, set its `id` to NEW, set `area` to NEW's area code when the item has an `area` or the tier is a page-plan tier, and record an `editorial` change with `renamed: OLD` and the summary (`--summary`, default `<OLD> renamed <NEW>`).
C4: `rename` MUST rewrite OLD to NEW in the citation keys of every other item of the tier, recording an `editorial` change with the same summary on each item it changes.
C5: Without `--text`, `rename` MUST leave clause, file and narrative text unchanged and list the mentions of OLD under `text_mentions` (item → clause labels and files; `narrative` → pages) with a `next` hint; with `--text` it MUST rewrite them, narrative pages in place, and list `pages_rewritten`.
C6: `rename` MUST print JSON with `renamed`, `to` and `records` (the renamed item first, then the items it rewrote).
C7: A rename record MUST NOT count as the item's last change for suspects (R-DOCS-019.C2).
