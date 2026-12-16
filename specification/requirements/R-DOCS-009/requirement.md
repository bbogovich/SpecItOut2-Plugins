---
id: R-DOCS-009
title: Choosing the tiers to release
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 9
hash: 41f471600f47
source: [F-DOCS-3]
constrained_by: [A-DOCS-1]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: With `--tier T`, `release` MUST release that tier, and stop with `release: no tier <T> (tiers: <names>)` when the project has no such tier.
C2: In a project with one tier, `release` MUST release it.
C3: With `--pending`, `release` MUST release every tier with pending content (an item or a change record at `version: pending`), and stop with `release --pending: no tier has pending content` when none has.
C4: With neither option, `release` MUST release the only tier with pending content, and otherwise stop with a message listing the tiers and naming `--tier` and `--pending`.
