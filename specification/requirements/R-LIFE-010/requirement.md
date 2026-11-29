---
id: R-LIFE-010
title: Change start and record
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-4, SRC-18]
requires: [R-LIFE-008]
reverse_engineered: true
hash: b3aa2c24c742
---

C1: `sio change` MUST act on the project's documents: the project itself, or for a prototype the first tier repository, its docs worktree.
C2: Outside a prototype, `sio change start ISSUE ID…` MUST check out the branch `change/<issue>` in the documents repository, creating it when it does not exist.
C3: In a prototype, `sio change start` MUST NOT create or check out a branch, and MUST report `"branch": null` with the `docs` path.
C4: `sio change start` MUST draft each named item with `sio-docs draft`, and MUST stop with `draft <ID> failed: <reason>` when one fails.
C5: Each `--new ID=collection:page:slot:title` MUST create the item with `sio-docs new`, the title defaulting to the ID and the slot to `main`.
C6: `sio change start` MUST print JSON with `branch`, `drafts` and `new`.
C7: `sio change record ISSUE --kind K --summary S` MUST run `sio-docs record <ID> --kind K --summary S --issue #<issue>` for every item folder holding a `.draft/` folder (outside `docs/`), and print `{"recorded": […]}`; `--kind` MUST default to `revision`.
