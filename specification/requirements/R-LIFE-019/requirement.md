---
id: R-LIFE-019
title: Specification coverage
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-8]
reverse_engineered: true
hash: 7277ecd0e09e
---

C1: `sio coverage` MUST read every requirement of the specification found up the chain, skipping retired ones, and with `--area A` only `R-A-` ones.
C2: Each row MUST give `id`, `version`, `clauses` (the `C` and `V` labels), `untested` (labels no `TC-*.md` `verifies`), `tests`, `changes` (`CR-*.md` count), `ledger` (the ledger status, when the project has a ledger) and `tokens` (cost records split evenly over the requirements each cites).
C3: The output MUST give `requirements`, `clauses`, `tested_clauses` and `gaps`: `untested_clauses`, `no_tests`, `not_implemented`, `outdated` and `issues_without_spec_ref` (open non-bug issues with no spec reference).
C4: `--by-cost N` MUST add the N costliest requirements; the rows MUST be omitted with `--gaps` or `--by-cost`.
