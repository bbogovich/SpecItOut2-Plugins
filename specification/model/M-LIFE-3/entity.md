---
id: M-LIFE-3
title: Ingest batch
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: entities
order: 999
reverse_engineered: true
hash: 65a7696fb017
---

F1: id: string · `ING-<n>`
F2: title: string · `--title`, else the first file's stem
F3: recorded: date
F4: sources: list · the `SRC-<n>` written by the batch
F5: status: string · `pending` when written
F6: issue: integer · the batch's issue, when `--issue` is given
R1: sources: → M-LIFE-2 (1..*)
