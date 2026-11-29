---
id: F-DOCS-10
title: The implementation ledger
status: active
version: 0.2.0
rev: 0
page: FEAT.DOCS
slot: features
order: 10
hash: 195ef13950df
source: [SRC-7, SRC-18]
requires: [F-DOCS-3]
reverse_engineered: true
---

G1: An implementation that does not record which version of each requirement it implemented must explore its code to find the specification changes it still needs.
C1: The implementation site holds a record per requirement implemented, `ledger/<R-ID>.md`: the requirement version processed, the date, the status, the issue, the change in the code and links to the affected pages, with every earlier entry kept.
C2: The record distinguishes in progress, implemented, partly implemented and removed, and is written only by `sio-docs ledger record`.
C3: `sio-docs ledger status` and `sio-docs ledger diff` compute, without reading the code, the requirements that are outdated or not started and the clause changes to apply.
C4: `sio-docs ledger page` generates a status page covering every requirement.
AC1: After a specification release changes an implemented requirement, `sio-docs ledger status --pending` lists it as `outdated`, together with the requirements never started.
AC2: A status page generated for a ledger kept outside the built site contains no links into the ledger.
