---
id: R-ISSUE-026
title: Offline writes and sync status
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: ba4cdea674d5
source: [F-ISSUE-6]
requires: [R-ISSUE-024]
constrained_by: [A-ISSUE-2, A-ISSUE-9]
order: 26
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: Creating an issue on a forge-backed project MUST create it on the forge first, so that its id is the forge's number, and MUST fail when the forge cannot be reached.
C2: Any other write on a forge-backed project MUST be pushed straight after its commit, waiting at most 5 seconds for a running sync.
C3: A push that fails MUST leave the write committed and successful, reported with `sync.pushed: false`, `pending: true` and the error.
C4: The issue file MUST list the fields not yet on the forge under `pending`, and a comment with no `forge-id` MUST count as pending (`comment-<n>`) from the moment it is committed.
C5: `sio issues sync` on a forge project MUST record its outcome in the index: the time of the last success, or of the last failure with its error, kept until a sync succeeds.
C6: `sio issues sync --status` MUST report per project `last_success`, `last_failure`, `error`, `pending` and `conflicted`, from the index alone.
C7: `sio issues sync --pull-only` MUST take the forge's changes and push nothing, leaving local changes pending; `--reindex` MUST rebuild the index from the branches only.
C8: In a workspace sync a project's failure MUST be reported with that project while the others sync; a single project's failure MUST be raised.
C9: On a project without a forge, `sync` MUST reindex from the branch and report an undecided forge with `forge_undecided`, `detected` and `next`.
