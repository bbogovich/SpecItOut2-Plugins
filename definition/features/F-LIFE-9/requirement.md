---
id: F-LIFE-9
title: Read a graduated prototype
status: active
version: 0.2.0
rev: 0
page: FEAT.LIFE
slot: features
order: 999
source: [SRC-14, SRC-11, SRC-18]
reverse_engineered: true
hash: a2f5fb522f81
---

G1: A production project rebuilt from a graduated VibeItOut prototype needs the prototype's evidence, read as frozen, and a way to see what has been carried over.
C1: The developer checks the reference to the frozen prototype (`sio proto status`).
C2: The analyst reads the evidence at the frozen tags: every item with its change history, unstable items, bugs per requirement, refactors, deferred issues and test cases (`sio proto evidence`).
C3: The developer sees which prototype items the production items cite and which are not carried (`sio proto coverage`).
AC1: `sio proto status` in a project with no `graduated_from` returns an error and exit code 1.
AC2: An item edited in the prototype's worktree after the freeze does not change `sio proto evidence`.
AC3: Every production item either cites a prototype item `Proto:ID@version` or is marked new; `sio proto coverage` reports `"ok": true` only when no citation is unresolved or pinned to another version.
