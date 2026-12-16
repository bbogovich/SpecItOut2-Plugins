---
id: R-DOCS-014
title: "Check: item integrity"
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 14
hash: cd63113e8bd2
source: [F-DOCS-5]
constrained_by: [A-DOCS-3]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `check` MUST report `<ID>: front matter id <id> differs from the folder name` for an item whose `id` differs from its folder's name.
C2: `check` MUST report `<ID>: area <AREA> is not in <source>/areas.md` for an item whose area code the tier's `areas.md` does not list.
C3: `check` MUST report `<ID>: base.md + CRs do not reproduce the current files (drift)` when the replayed state's hash differs from the current one, and `<ID>: replay failed: <reason>` when replay fails.
C4: `check` MUST report `<ID>: hash <stored> != content <computed> (edited without a change record)` for an item other than a new one (R-DOCS-004.C8).
C5: `check` MUST report an item whose `rev` differs from its number of records, whose records are not numbered 1 to n, or whose `version` differs from its newest record's.
C6: `check` MUST report a record citing a released version with no change set, and `VERSION <v> != newest change set <v>`.
C7: `check` MUST report `<ID>: alias <old> is also an item's ID` for an alias that is another item's ID.
