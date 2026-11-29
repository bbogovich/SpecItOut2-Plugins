---
id: R-VIBE-012
title: Commit path selection
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 12
source: [F-VIBE-5]
requires: [R-VIBE-010]
reverse_engineered: true
hash: 51f4ebc9bf24
---

C1: Without `--code`, `vio commit` MUST take every changed file of main, untracked files included; with `--code PATH` (repeatable) only changed files equal to or under one of the paths.
C2: Without `--docs`, `vio commit` MUST take every changed file of the docs worktree; with `--docs PATH` (repeatable) only those equal to or under the paths, plus the compiled site (`docs/` and `mkdocs.yml`).
C3: `vio commit` MUST NOT commit `.claude/`, `.specitout/costs.jsonl` or `.specitout/run.json`, with or without paths.
C4: `vio commit` MUST list the changed files it left in either worktree, apart from those of C3, in `left_uncommitted`, at most 20.
C5: A renamed file MUST be selected by its new path.
