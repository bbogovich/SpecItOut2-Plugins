---
id: R-VIBE-013
title: Commit lock
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 13
source: [F-VIBE-5]
constrained_by: [A-VIBE-1]
reverse_engineered: true
hash: 870d038a6934
pins: [specification@0.7.1]
---

C1: `vio commit` MUST hold the lock file `vibeitout-commit.lock` in the repository's common git directory from before it selects changes until after its last commit, covering both worktrees' indexes.
C2: The lock MUST be created exclusively and hold the process id and the time.
C3: A `vio commit` finding the lock taken MUST retry every half second for up to 30 seconds and then be refused ("another session is committing (lock …); retry when it finishes").
C4: A lock file older than ten minutes MUST be removed as stale.
C5: The lock MUST be released when the command ends, a refusal included.
