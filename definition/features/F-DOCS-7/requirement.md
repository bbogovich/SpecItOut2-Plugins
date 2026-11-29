---
id: F-DOCS-7
title: Suspect citations within and across tiers
status: active
version: 0.2.0
rev: 0
page: FEAT.DOCS
slot: features
order: 7
hash: ead99bf3829a
source: [SRC-4, SRC-5]
requires: [F-DOCS-3]
reverse_engineered: true
---

G1: When an item changes, the items citing it may need to change too, and finding them must not rely on someone remembering to look.
C1: A citation within a tier is suspect when the cited item changed in a version after the citing item last changed or was reviewed.
C2: Across tiers, each item records `pins`, the versions of the upstream tiers when it last changed, and a citation is suspect when the upstream item changed after that pin; a citation of one clause only when that clause changed.
C3: Upstream tiers are read in place in the same repository, or from another repository named in `.specitout/docs.json`.
C4: `sio-docs suspects` lists the suspect citations, and the citations of an upstream tier the item has no pin of.
C5: A suspect reviewed with nothing to change is settled with `sio-docs repin`, which writes no change record.
AC1: After a definition release changes a feature, `sio-docs suspects --tier design` lists the design item citing it, while a citation of an unchanged clause of that feature stays clear.
AC2: After `sio-docs repin <ID>`, the item has no suspect citation and no new change record.
