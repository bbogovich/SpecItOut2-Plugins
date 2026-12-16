---
id: R-DOCS-012
title: Generated history, diagrams and builds at a version
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 12
hash: 41f422be15f2
source: [F-DOCS-4]
constrained_by: [A-DOCS-3]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `build` MUST add to the table under a page's `## Revision history` one row `| <version> | <date> | <summaries> |` for each released version at which an item placed on the page has a change record or was created (`New <ID>: <title>`), unless the table has a row for that version, taking the date from the change set and sorting the rows newest first.
C2: When the page's newest revision row is newer than its version key (`page_version_key`, default `spec_version`), `build` MUST set that key to the newest version and `updated` to its date.
C3: `build` MUST replace `<!-- changes -->` with a table `| Version | Date | Pages | Summary |` of every change set, newest first, and add no generated revision rows to that page.
C4: `build` MUST replace `<!-- diagram: er -->` with a Mermaid `erDiagram` of the tier's model entities, fields taken from `F` clauses written `name: type …` and relations from `R` clauses written `name: → M-AREA-n (cardinality) …`.
C5: `build` MUST replace `<!-- diagram: components -->` with a Mermaid `flowchart LR` of the tier's architecture elements, edges taken from `U` clauses written `uses A-AREA-n — label`.
C6: `build --at V` MUST build each item as replayed at V with today's placement, leave out items that did not exist at V, ignore change sets, records and revision rows after V, and leave out pages whose revision table has no row at or before V.
