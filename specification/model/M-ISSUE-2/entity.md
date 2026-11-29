---
id: M-ISSUE-2
title: Comment file
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: entities
hash: 1e4b47e1eca5
order: 2
reverse_engineered: true
---

F1: issue: integer · id: integer · the comment number, in `issues/issue-NNNNN-CC.md`
F2: created, modified: UTC timestamps · created-by: actor · modified-by: list of actors
F3: forge-id: string · the forge's comment id, once pushed
R1: issue: → M-ISSUE-1 (1)
I1: A comment file MUST never be overwritten by an addition; only a person's edit, sync's import of a forge edit, and sync's renumbering of an unpushed comment change one.
