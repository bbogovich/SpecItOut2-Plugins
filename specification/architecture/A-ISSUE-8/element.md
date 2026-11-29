---
id: A-ISSUE-8
title: Forge clients
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: elements
hash: 9dd4df0495ac
realizes: [F-ISSUE-6]
level: module
order: 8
reverse_engineered: true
---

P1: provides: `GitHub` and `Gitea` REST clients behind `ForgeClient` — list issues and comments, create, edit, set labels, add comments, list and create labels, label actor, token login, numbers taken (`runtime/specitout/issues/forge.py`)
P2: provides: `embed_meta` and `strip_meta`, the hidden body block; `normalise_issue` and `normalise_comment` to the local field names
P3: provides: `client_for(project)`
K1: The forge clients MUST use the standard library's `urllib` only.
K2: The forge clients MUST never read a token from sdd.json.
