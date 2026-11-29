---
id: R-LIFE-011
title: Change validate and outside drafts
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-4, SRC-18]
reverse_engineered: true
hash: 3cd669858482
---

C1: `sio change validate` MUST run `sio-docs build` and print JSON with `open_drafts`, `check` (the check's output lines), `suspects` (the suspects' output lines), `pending_records` (every `CR-*.md` whose first 400 characters contain `version: pending`) and `ok`.
C2: `ok` MUST be true only when no draft is open and no check line contains `FAIL`.
C3: `sio change drafts` MUST list every item holding a `.draft/` folder with its `id`, `path` and `changed` (the files in the draft that are new or differ from the item's).
C4: `sio change drafts` MUST report the current `branch` and `adopted` (true on a `change/` branch), and when drafts exist outside a change branch a `next` step: adopt them with `sio change start <issue> <IDs…>`.
