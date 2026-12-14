---
id: R-VIBE-012
title: Commit path selection
status: active
version: 0.3.0
rev: 1
page: VIBE.1
slot: reqs
order: 12
source: [F-VIBE-5, SRC-20]
requires: [R-VIBE-010]
reverse_engineered: true
hash: dc6d7f3c8761
---

C1: With neither `--code` nor `--docs`, `vio commit` MUST take every changed file of both worktrees, untracked files included; with `--code PATH` (repeatable) only changed files equal to or under one of the paths.
C2: With `--docs PATH` (repeatable) only those equal to or under the paths, plus the compiled site (`docs/` and `mkdocs.yml`).
C3: `vio commit` MUST NOT commit `.claude/`, `.specitout/costs.jsonl` or `.specitout/run.json`, with or without paths.
C4: `vio commit` MUST list the changed files it left in either worktree, apart from those of C3, in `left_uncommitted`, at most 20.
C5: A renamed file MUST be selected by its new path.
C6: When only one of `--code` and `--docs` is given, `vio commit` MUST commit nothing from the other worktree and list its changes in `left_uncommitted`.
