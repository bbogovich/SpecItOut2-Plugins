---
id: F-ISSUE-6
title: Two-way sync with GitHub and Gitea
status: active
version: 0.2.0
rev: 0
page: FEAT.ISSUE
slot: features
hash: 0aa6a347514c
source: [SRC-8, SRC-3, SRC-17, SRC-18]
order: 6
reverse_engineered: true
---

G1: A project kept on GitHub or Gitea must let people work on the forge's own pages, while the branch stays the record and the client's rules still hold.
C1: `sio issues sync` reconciles the branch and the forge field by field against the values both last agreed on.
C2: A change on one side is taken; a change on both sides is a conflict, shown on both sides and never resolved automatically.
C3: A forge change that breaks a client rule is refused, undone on the forge and explained in a comment.
C4: Fields the forge has no place for (priority, dependencies, spec references, spec version, links, state reason) travel in metadata comments.
C5: Writes made while the forge is unreachable stay pending on the branch and go out with the next sync.
C6: Forge tokens come from an environment variable, the global configuration or the signed-in `gh` or `gt` account, never from the repository.
AC1: With the forge stopped, `sio issues label` and `sio issues comment` succeed and the issue shows `sync.pending`; the next sync pushes them.
AC2: A priority changed on both sides keeps each side's value, and both sides carry a comment with the diff.
AC3: A second lifecycle label added on the forge is refused at the next sync and removed from the forge.
AC4: `sio issues sync --status` reports the last success, last failure, error, and pending and conflicted counts without any network request.
