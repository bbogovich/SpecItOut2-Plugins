---
id: R-DOCS-004
title: Creating an item
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 4
hash: 924044988be5
source: [F-DOCS-1]
constrained_by: [A-DOCS-1]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `new ID --title T` MUST create the item in the tier named by `--tier`, else the first tier of `.specitout/docs.json`, and in the collection named by `--collection`, else (in a page-plan tier) the collection whose `prefix` list holds the ID's prefix, else the tier's first collection.
C2: `new` MUST create the folder `<source>/<collection dir>/<ID>`, or `<item folder>/<collection>/<ID>` with `--within ITEM`, and MUST stop with `<ID> exists` when the folder exists.
C3: In a slot tier, `new` MUST write `id`, `title`, `status: draft`, `version: pending`, `rev: 0`, `page` (from `--page`), `slot` (from `--slot`, default `main`) and `order` (from `--order`, default 999).
C4: In a page-plan tier, `new` MUST write `id`, `title`, `status: draft`, `version: pending`, `rev: 0`, `maturity: stub`, `area` (the middle part of a three-part ID) and `order` only when `--order` is given.
C5: In a slot tier whose source has an `areas.md`, `new` MUST refuse an ID whose area code is not listed, removing the folder and stopping with `<ID>: area <AREA> is not in <source>/areas.md — add its row first`.
C6: With `--within ITEM`, `new` MUST write `scope: ITEM`.
C7: `new` MUST write the collection's `template` clauses and prose — by default `C1` and `V1` TODO clauses and a prose of Requirement, Rationale and Verification paragraphs — then the content hash, and print the item's folder.
C8: `check` MUST NOT compare the stored hash of an item at `version: pending` and `rev: 0`, so a new item is edited in place until its first release.
