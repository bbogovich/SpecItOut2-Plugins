---
id: A-ISSUE-6
title: Project resolver
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: elements
hash: 35ebda1ae346
realizes: [F-ISSUE-2, F-ISSUE-7]
level: module
order: 6
reverse_engineered: true
---

P1: provides: `resolve` → `Project` (root, key, name, backend, sdd, worktree, workspaces; `kinds`, `kind_for`, `declared_labels`) (`runtime/specitout/issues/project.py`)
P2: provides: `parse_remote`, `detect_forge`, `forge_decision`, `gitea_hosts`, `load_workspaces`
U1: uses A-ISSUE-4 — `git rev-parse` and `git config` through gitops
K1: The project resolver MUST read the app's workspace store (`~/.claude/specitout-workspaces.json`) and never write it.
