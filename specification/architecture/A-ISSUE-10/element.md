---
id: A-ISSUE-10
title: Forge choice and migration
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: elements
hash: bce959e28394
realizes: [F-ISSUE-7]
level: module
order: 10
reverse_engineered: true
---

P1: provides: `forge_status`, `migrate`, `create_repo`, `undecided`, `require_decided`, `forge_clis` (`runtime/specitout/issues/migrate.py`)
U1: uses A-ISSUE-8 — numbers taken, creation
U2: uses A-ISSUE-9 — baselines and the sync after migration
U3: uses A-ISSUE-6 — remote detection
K1: Forge choice and migration MUST write only the forge keys of sdd.json, read from disk.
K2: Forge choice and migration MUST never choose a forge on its own: it reports and acts only on an explicit command.
