---
id: A-LIFE-4
title: Prototype reader
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: elements
order: 999
level: module
realizes: [F-LIFE-9]
reverse_engineered: true
hash: 46615813df9a
---

P1: provides: `sio proto status|evidence|coverage` (`SpecItOut/scripts/promote.py`)
U1: uses A-LIFE-1 — project discovery and `env`
U2: uses `sio_docs.parse_fm` and the issue client's front-matter reader (`specitout.issues.frontmatter`)
K1: The prototype reader MUST read the prototype only through `git show` and `git ls-tree` at its tags.
K2: The prototype reader MUST NOT write to the prototype repository.
