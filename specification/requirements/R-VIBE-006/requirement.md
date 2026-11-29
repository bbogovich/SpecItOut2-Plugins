---
id: R-VIBE-006
title: Adopting an existing repository
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 6
source: [F-VIBE-2]
requires: [R-VIBE-002]
reverse_engineered: true
hash: 2fd755ccb999
---

C1: With `--existing`, `--dir` MUST name the repository itself, and the docs worktree MUST be `<parent of dir>/<folder name>.docs`, named after the folder, not `--name`.
C2: `--existing` MUST refuse when `--dir` has no `.git` ("is not a git repository").
C3: `--existing` MUST refuse when the repository has uncommitted changes, untracked files included ("has uncommitted changes; commit or stash them first").
C4: `--existing` MUST refuse when the repository already has a `docs` branch.
C5: `--existing` MUST copy no template files and run no scaffold; the only files it writes on the code branch MUST be `CLAUDE.md`, `.gitignore` (when it lacks the run-state line), `.claude/settings.json` and `.specitout/sdd.json`.
C6: It MUST commit exactly those files on the repository's current branch with the subject `Adopt VibeItOut for <name>: manifest, CLAUDE.md, settings; documents on the docs branch`.
C7: The plan MUST carry an `existing` note and list the current branch first in `branches`.
