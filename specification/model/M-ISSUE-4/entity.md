---
id: M-ISSUE-4
title: Page note
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: entities
hash: 536dff59daf0
order: 4
reverse_engineered: true
---

F1: id: integer · in `notes/note-NNNNN.md`
F2: page: string · the documentation page, relative
F3: anchor: map · as R-ISSUE-031.C1
F4: promoted-to: integer or null · the issue it became
F5: created: UTC timestamp · created-by: actor
R1: promoted-to: → M-ISSUE-1 (0..1)
I1: A note MUST be written once; `promoted-to` MUST be set at most once and is the only later change.
