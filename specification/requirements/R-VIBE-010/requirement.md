---
id: R-VIBE-010
title: Commit preconditions and refusals
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 10
source: [F-VIBE-5]
constrained_by: [A-VIBE-1]
reverse_engineered: true
hash: b1496675df19
---

C1: `vio commit` MUST be refused when the prototype is frozen ("the prototype is frozen; nothing more is committed here").
C2: `vio commit` MUST be refused when the docs worktree folder is missing, naming the `git worktree add` command that restores it.
C3: `vio commit` MUST be refused when a selected changed path on main lies under `definition/`, `design/`, `specification/` or `implementation/`, naming the paths and the docs worktree they belong in.
C4: `vio commit` MUST run `vio-docs build` in the docs worktree before selecting document changes, and MUST be refused when the build fails.
C5: `vio commit` MUST be refused when code changed and no document did, unless `--no-doc-change REASON` is given ("code changed but no document did …").
C6: `vio commit` MUST be refused when neither worktree has a selected change ("nothing to commit in either worktree").
C7: `vio commit` MUST be refused, committing nothing, when `vio-docs check` fails in the docs worktree, quoting up to eight FAIL lines.
C8: An absolute `--code` or `--docs` path MUST lie inside its worktree, or `vio commit` MUST be refused ("<path> is not inside <worktree>").
