---
id: ADR-LIFE-3
title: Prototype evidence is read from git tags
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: decisions
order: 999
reverse_engineered: true
hash: 866c6bcbf525
---

D1: `sio proto` reads the prototype only at its frozen tags, with `git show <tag>:<path>`, never from its worktrees.
O1: rejected: reading the prototype's worktrees — an edit after the freeze would change the evidence.
C1: The prototype repository and its tags must be present; their absence is reported as a problem and blocks evidence and coverage.
