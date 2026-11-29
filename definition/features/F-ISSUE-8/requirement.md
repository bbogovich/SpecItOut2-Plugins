---
id: F-ISSUE-8
title: Implementation state derived from commits
status: active
version: 0.2.0
rev: 0
page: FEAT.ISSUE
slot: features
hash: 7c2e8833cb6c
source: [SRC-7, SRC-17]
order: 8
reverse_engineered: true
---

G1: Whether an implementation issue has been built should be read from git, not trusted to a label.
C1: Each implementation issue has a commit indicator derived from git: the commits that cite it, and the newest one.
C2: `sio issues queue --check` flags open implementation issues whose lifecycle label contradicts the indicator.
AC1: Two commits whose messages cite `#5` give issue 5 the indicator `2 commits · <newer short SHA>`.
AC2: An issue at `ready` with a citing commit is flagged; relabelling an issue never changes its indicator.
