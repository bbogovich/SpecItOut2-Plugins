---
id: A-ISSUE-13
title: Prototype issue shim
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: elements
hash: 591075c1ae52
realizes: [F-ISSUE-2]
level: module
order: 13
reverse_engineered: true
---

P1: provides: `VibeItOut/scripts/issues.py`, run by `vio` for every command that is not VibeItOut's own
U1: uses A-ISSUE-6 — wraps `project.resolve`
U2: uses A-ISSUE-1 — then runs `sio.main()`
K1: The prototype shim MUST NOT edit the copied client; it only patches project resolution before importing `sio`.
