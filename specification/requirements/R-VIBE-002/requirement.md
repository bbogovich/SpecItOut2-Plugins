---
id: R-VIBE-002
title: "Prototype initialization: branches, worktree and commits"
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 2
source: [F-VIBE-1]
requires: [R-VIBE-001]
constrained_by: [A-VIBE-1, ADR-VIBE-1]
reverse_engineered: true
hash: 61f650f5bba0
pins: [specification@0.7.1]
---

C1: With `--apply`, `vio init` MUST create the repository folder and, when it has no `.git`, initialize it with the branch `main`.
C2: For a new repository it MUST commit every file on main (`git add -A`) with the subject `Initialize <name>: a VibeItOut prototype (<template>)`.
C3: It MUST add the docs worktree with `git worktree add --orphan -b docs <docs worktree>`, write the documentation files there, run `vio-docs build`, and commit them with the subject `Documentation tiers for <name>: <tiers>`.
C4: A failing `vio-docs build` in the new docs worktree MUST be a refusal quoting the end of its output.
C5: When the repository has no `issues` branch, `vio init` MUST create one whose single commit has the empty tree and the subject `Create orphan issues branch (SpecItOut issue history)`.
C6: It MUST run `vio-docs check` last and report `docs_check: "OK"` when it passes, or else the last five lines of its output.
C7: Where git has no `user.email` configured, its commits MUST use the identity `VibeItOut <vibeitout@localhost>`.
C8: The result MUST carry `applied: true`, the plan, `scaffold_run`, `docs_check` and a `next` step naming the repository and `vio run play`.
