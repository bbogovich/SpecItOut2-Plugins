---
id: R-DOCS-022
title: Promoting a scoped item
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 22
hash: 9258f92a504a
source: [F-DOCS-8]
constrained_by: [A-DOCS-1]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `promote ID --summary S` MUST stop with `<ID> is already global` when the item has no `scope` or has `scope: global`, and with `<folder> exists` when its collection's global folder for the ID exists.
C2: `promote` MUST move the item's folder to `<source>/<collection dir>/<ID>`, set `scope: global` and record a `revision` with the summary (and `--issue`), printing the record's path.
