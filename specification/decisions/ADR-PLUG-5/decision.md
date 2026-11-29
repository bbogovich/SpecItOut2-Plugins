---
id: ADR-PLUG-5
title: A released version is never rebuilt with different contents
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: decisions
order: 5
source: [SRC-17]
reverse_engineered: true
hash: 49809133fdb3
---

D1: A version folder under `release/` is immutable: the build keeps an identical one and fails on a different one.
O1: rejected: overwriting a release — Claude Code caches installs by version, so the change would never reach an installed copy.
C1: Every shipped change needs a version bump in `plugin.json` and the plugin's `CHANGELOG.md` (R-PLUG-006.C3).
C2: Old versions accumulate in `release/` and are removed by hand.
