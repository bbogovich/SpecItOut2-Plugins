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
<!-- file: TC-1.md -->
---
id: TC-1
title: Named paths and never-staged files
verifies: [C1, C2, C3, C4]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_06b_commit_takes_only_the_named_paths` — with `--code src/acme/cli.py --docs implementation/narrative/index.md`, the code commit holds only `src/acme/cli.py`, the docs commit holds the named page and not the other one, `left_uncommitted` lists `src/acme/other.py` and not `.claude/settings.json`; a second commit without paths takes the rest but leaves `.claude/settings.json` modified.
<!-- file: TC-2.md -->
---
id: TC-2
title: Renames
verifies: [C5]
---

After `git mv a.py b.py` on main, `vio commit --code b.py` commits the rename. No automated test yet.
<!-- file: prose.md -->
Naming paths is how concurrent sessions (the chat session, the runner, several auditors) avoid
committing each other's work (policy vibe-flow).
