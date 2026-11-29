---
id: F-VIBE-10
title: One vio command for every verb
status: active
version: 0.2.0
rev: 0
page: FEAT.VIBE
slot: features
order: 10
source: [SRC-3, SRC-14]
reverse_engineered: true
hash: 891d42e605d0
---

G1: Agents and developers use one command name, `vio`, for the prototype's verbs, the shared lifecycle commands and the issue client.
C1: `vio` routes `run`, `commit`, `health`, `graduate` and `init --layout prototype` to the prototype commands; other `init` layouts and `env`, `context`, `change`, `handoff`, `reconcile` and `source` to the shared lifecycle; `templates` to the template catalogue; everything else to the issue client.
C2: Every prototype command prints one JSON document; an error prints `{"error": …}`.
C3: Exit codes tell success (0), a refusal or failed step (1) and bad usage (2) apart.
C4: A prototype command works from the main worktree, any folder below it, or the docs worktree.
AC1: `vio run sideways` exits 2 with an `error` key; `vio health` outside a prototype exits 1.
AC2: `vio source add` run in the docs worktree writes its source into that worktree's `definition/sources/`.
