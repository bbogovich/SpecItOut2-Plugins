---
id: F-VIBE-2
title: Adopt an existing repository as a prototype
status: active
version: 0.2.0
rev: 0
page: FEAT.VIBE
slot: features
order: 2
source: [SRC-14]
requires: [F-VIBE-1]
reverse_engineered: true
hash: 75c5202a45c6
---

G1: A developer whose code already exists wants the prototype process without starting a new repository.
C1: `vio init --layout prototype --existing --dir <repository>` adopts the repository at `--dir`, on the branch it is on.
C2: Adoption keeps every existing file and writes only the manifest, a CLAUDE.md section (appended), the merged session settings and one `.gitignore` line.
C3: The docs worktree is placed beside the repository and named after its folder (`../<folder>.docs`).
C4: Adoption refuses a repository with uncommitted changes, one that already has a `docs` branch, and one that already holds a manifest.
AC1: The adoption commit changes exactly `.claude/settings.json`, `.gitignore`, `.specitout/sdd.json` and `CLAUDE.md`.
AC2: An existing CLAUDE.md, permission list and `.gitignore` keep their content, with the prototype's additions after it.
AC3: Adopting with an untracked file present exits 1 with an error naming uncommitted changes.
AC4: A second adoption of the same repository exits 1.
