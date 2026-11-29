---
id: M-LIFE-6
title: Release record
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: entities
order: 999
reverse_engineered: true
hash: 89960cac1773
---

F1: version: string
F2: date: date
F3: go: string · `human:<alias>` (or the configured automatic actor)
F4: versions: JSON map · every project version up the chain
F5: since: string · the tag compared from, or `start`
F6: override: string · the PO's reason when readiness failed
F7: body: notes, work items, fixes, readiness table
I1: A release record MUST NOT be rewritten once written.
