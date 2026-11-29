---
id: R-ISSUE-006
title: The issues branch store
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 28e68bb9ed8f
source: [F-ISSUE-1, F-ISSUE-6]
constrained_by: [A-ISSUE-4]
decisions: [ADR-ISSUE-1]
order: 6
reverse_engineered: true
---

C1: The branch store MUST keep a project's issues on its `issues` branch: the existing local branch, else a branch tracking `origin/issues`, else a new orphan branch with an empty tree.
C2: The branch store MUST work the branch through its own worktree in the `issues.worktrees` directory (default `~/.claude/specitout/worktrees`), named `<project-name slug>-<first 10 hex digits of the SHA-1 of the project key>`.
C3: The branch store MUST refuse to write while the `issues` branch is checked out in any other worktree, naming that checkout.
C4: Every mutation MUST be one commit on the branch whose message is `issue #<n>: <verb>` (or `note #<n>: …`, `queue: …`) followed by a line `Actor: <actor>`.
C5: The branch store MUST supply the identity `SpecItOut <specitout@localhost>` only when the repository has no `user.email`, and MUST NOT skip the repository's hooks.
C6: The branch store MUST serialise a project's writes with an exclusive lock on `<worktree>.lock`, held across read, modify and commit.
C7: A writer that cannot take the lock within `SPECITOUT_LOCK_TIMEOUT` seconds (default 10) MUST fail with a message saying the store is locked and to retry.
C8: The `issues` branch MUST be the authoritative record of a project's issues, comments, notes and queue, for every backend.
C9: On a forge-backed project, every write except creation MUST be committed to the branch first and pushed afterwards (R-ISSUE-026).
C10: A write whose commit succeeded MUST NOT be reported as failed because a later step (the index update, the push) failed.
