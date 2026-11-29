---
id: M-LIFE-4
title: Verification item set
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: entities
order: 999
reverse_engineered: true
hash: 611ce5d21253
---

F1: id: string · `V-<issue>`
F2: issue: integer · the verification issue
F3: work_item: string
F4: items: list of {id `V-<issue>.<k>`, kind `verify|accept`, ref, title, steps, expected, manual_why, replaces, replaced_by, created, created_by, events}
F5: events: list of {at, actor, outcome `pass|fail|skip`, observed, decision, bug?}
F6: accepted: {at, by} or absent
F7: delivered: string · the release version that delivered the set
I1: An event's `decision` MUST be true only for a `human:` actor.
I2: A set MUST belong to one work item.
