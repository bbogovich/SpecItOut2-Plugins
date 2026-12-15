---
id: A-LIFE-1
title: Lifecycle CLI
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: elements
order: 999
level: module
realizes: [F-LIFE-1, F-LIFE-3, F-LIFE-4, F-LIFE-5, F-LIFE-6]
reverse_engineered: true
hash: 90ebada26101
---

P1: provides: `sio env`, `init`, `context`, `change start|record|validate|apply|drafts`, `handoff`, `reconcile` and `source add|ingest` (`shared/scripts/lifecycle.py`)
P2: provides: `find_project`, `env`, `docs` and `run` to the stage steps (A-LIFE-3) and the prototype reader (A-LIFE-4)
P3: provides: the layout table `LAYOUTS`, the profile derivation tables and `impl_plan` used by init and its tests
U1: uses A-LIFE-2 — template matching, rendering and merging for the implementation tier
U2: uses the documents tool `sio-docs` (`lib/sio_docs.py`) — new, draft, record, release, build, check, suspects, changes, lens, show
U3: uses the issue client through `bin/sio issues …` — show, create, label, close
D1: data owned: M-LIFE-1 (written at init), M-LIFE-2, M-LIFE-3
K1: The lifecycle CLI MUST use the Python standard library only.
K2: The lifecycle CLI MUST NOT write a tier's history files itself; drafts, records and releases MUST go through `sio-docs`.
K3: Every command MUST print JSON, except `sio context`, which prints plain text.
<!-- file: prose.md -->
The lifecycle steps more than one skill or agent performs, as one script, so every caller does them the same way
and none of it costs context to describe (ADR-LIFE-1).
