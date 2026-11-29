---
id: A-ISSUE-4
title: Issues branch store
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: elements
hash: f179f81aca04
realizes: [F-ISSUE-1]
level: module
order: 4
reverse_engineered: true
---

P1: provides: `LocalStore` — issue, comment, note and queue files on the `issues` worktree, with `locked()`, atomic writes and one commit per write (`runtime/specitout/issues/store.py`)
P2: provides: the git mechanics — orphan branch, dedicated worktree, commit with fallback identity (`runtime/specitout/issues/gitops.py`)
P3: provides: the front-matter codec — a YAML subset that keeps unknown keys verbatim (`runtime/specitout/issues/frontmatter.py`)
U1: uses A-ISSUE-7 — the queue file's key order
D1: owns: M-ISSUE-1, M-ISSUE-2, M-ISSUE-3, M-ISSUE-4 as files on the `issues` branch
K1: The branch store MUST never write through a developer's checkout of the `issues` branch.
K2: Callers MUST hold `locked()` while writing.
