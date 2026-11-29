---
id: M-ISSUE-3
title: Work queue entry
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: entities
hash: 06964693ab1a
order: 3
reverse_engineered: true
---

F1: seq: integer · ascending, never reused
F2: issue: integer · action: enum `review`, `implement`, `apply`
F3: state: enum · `planned`, `waiting`, `in-progress`, `done`, `failed`, `cancelled`
F4: run: string or empty · `<UTC>-<pid 6 hex><random 4 hex>` or `<UTC>-unowned-<random 8 hex>`
F5: queued: UTC timestamp · queued-by: actor · started, finished: UTC timestamp or null
R1: issue: → M-ISSUE-1 (1)
I1: An issue MUST have at most one entry in `planned`, `waiting` or `in-progress`.
I2: A planned entry MUST have no run.
