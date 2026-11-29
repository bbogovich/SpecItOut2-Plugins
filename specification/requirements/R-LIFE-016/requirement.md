---
id: R-LIFE-016
title: Verification and acceptance items
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-7, SRC-18]
reverse_engineered: true
hash: d1205870ff64
---

C1: `sio items` MUST keep each issue's items in `verification/V-<issue>.json` under the implementation site (the `ledger.site` of `.specitout/docs.json`, else `.specitout/`), and MUST regenerate `verification/index.md` after every write.
C2: `sio items add` MUST require `--work-item`, `--issue`, `--kind` (`verify` or `accept`), `--ref` (repeatable) and `--title`, MUST number the item `V-<issue>.<k>`, and MUST refuse a set that belongs to another work item.
C3: `--replaces V-n.k` MUST be refused unless that item has failed, and MUST mark the failed item `replaced_by` the new one.
C4: `sio items result ITEM --outcome pass|fail|skip` MUST record an event with the time, the actor, the outcome and `--observed`; the event MUST be a decision only for a `human:` actor (`SPECITOUT_ACTOR`), and an agent's result MUST be reported as an observation.
C5: A replaced item MUST NOT take a result.
C6: With `--bug` on a failed result, the command MUST file a `bug` issue citing the item's requirement references, its expected and observed results, and link it in the event.
C7: An item's state MUST be `replaced`, else that of its last decision (`passed`, `failed`, `skipped`), else `pending`.
C8: `sio items status [--work-item W]` MUST report each set's items with their state, and the counts `pending` and `failed`.
C9: `sio items accept --work-item W` MUST be refused unless the actor is `human:`, and refused unless every acceptance item passed and every verification item passed or was skipped; it MUST record `accepted` with the date and the actor.
