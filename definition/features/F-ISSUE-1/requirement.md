---
id: F-ISSUE-1
title: Issues kept in the repository
status: active
version: 0.2.0
rev: 0
page: FEAT.ISSUE
slot: features
hash: bf0e23f795a3
source: [SRC-8, SRC-3, SRC-17, SRC-18]
order: 1
reverse_engineered: true
---

G1: A project's issues, comments and work queue need to live with the project, survive the loss of any service or database, and never touch the developer's code checkout.
C1: The issue client keeps every issue, comment, page note and the work queue as Markdown files on an orphan `issues` branch of the project's own repository.
C2: Every change is one commit on that branch whose message names the actor.
C3: The branch is worked through a worktree outside the project directory, so the code checkout and the code history never contain issue files.
C4: A project without a forge (`forge: none`) needs nothing else: no server and no account.
AC1: After `sio issues create` in a project with no forge, the `issues` branch has one new commit whose message ends `Actor: <actor>`, and `git status` of the project checkout is unchanged.
AC2: Deleting the issue database and running `sio issues list` again returns the same issues.
AC3: Two writers on one project never interleave: the second waits for the lock, or fails with a message to retry.
