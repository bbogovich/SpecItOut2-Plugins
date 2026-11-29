---
id: A-VIBE-5
title: VibeItOut policies
status: active
version: 0.2.0
rev: 0
page: ARCH.VIBE
slot: elements
order: 5
realizes: [F-VIBE-3, F-VIBE-4, F-VIBE-6, F-VIBE-8]
level: module
reverse_engineered: true
hash: c8429aec0a89
---

P1: provides: the policy topics `vibe-flow`, `vibe-queue`, `vibe-audit` and `graduation`, loaded with `vio-policy need|show`
P2: provides: guard triggers — `vibe-flow` before `vio commit`, `vibe-queue` before `vio run play|pause|stop`, `graduation` before `vio graduate --freeze|--to`
P3: provides: extensions of the shared topics — `spec-format` on edits under `specification/(requirements|architecture|model|decisions|views)/`, `docs-sites` on edits under `implementation/narrative/`
K1: Each rule MUST live in exactly one policy; the build's policy audit fails otherwise.
