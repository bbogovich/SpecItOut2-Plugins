---
id: R-DOCS-026
title: Ledger status, diff and page
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 26
hash: fb5b6e49bcc0
source: [F-DOCS-10]
constrained_by: [A-DOCS-1]
requires: [R-DOCS-025]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: The ledger MUST give each requirement of the ledger's `collections` (default every collection) a state: `removal pending` when it is retired, removed or absent at the version asked for but its record is not `removed`; else `not started` without a record; `in progress`; `outdated` when the recorded version is older than the requirement's; `partial`; or `implemented`.
C2: `ledger status [ID…] [--area A] [--pending] [--at V]` MUST print `<ID> · <state> · ledger <version or —> · spec <version or —>`, with ` · #<issue>` when recorded, then `# <count> <state>, …`; `--area` MUST keep IDs starting `R-<A>-`, and `--pending` the states outdated, not started, removal pending and partial.
C3: `ledger diff ID…` MUST print `## <ID> · no longer in the specification — remove its implementation`, `## <ID> · not started · implement all of it at <version>` with its clauses, `## <ID> · current at <version>`, or `## <ID> · <recorded> → <current>` with the clause operations between the two versions.
C4: `ledger page` MUST write `<site>/<status_page>` (default `requirements-status.md`) with a section per state — Changes pending, In progress, Partly implemented, Removed from the specification, still implemented, Not started, Implemented — each with its count and a table `| Requirement | Title | Implemented | Specification | Date | Issue |`.
C5: `ledger page` MUST link a requirement to its ledger record only when the ledger folder lies inside the site folder and the record exists.
