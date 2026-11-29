---
id: A-ISSUE-11
title: Commit indicator
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: elements
hash: bb7151df389e
realizes: [F-ISSUE-8]
level: module
order: 11
reverse_engineered: true
---

P1: provides: `History` (one `git log` over the project's refs, `indicator`, `resolve`), `contradiction`, `matches_filter`, `FILTERS` (`runtime/specitout/issues/commits.py`)
K1: The commit indicator MUST read git only and write nothing.
