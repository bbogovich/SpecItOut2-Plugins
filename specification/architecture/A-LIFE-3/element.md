---
id: A-LIFE-3
title: Stage steps
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: elements
order: 999
level: module
realizes: [F-LIFE-7, F-LIFE-8]
reverse_engineered: true
hash: aa7b2bd8722f
---

P1: provides: `sio items`, `correct`, `release`, `coverage`, `plan` and `config` (`SpecItOut/scripts/stages.py`)
U1: uses A-LIFE-1 — project discovery, `env` and `sio-docs` calls
U2: uses the issue client through `bin/sio issues …` — show, list, create, edit, label, comment, queue
U3: uses `shared/scripts/cost.py` and `shared/scripts/delegate.py` — cost records and delegation functions
D1: data owned: M-LIFE-4, M-LIFE-6
K1: A refusal MUST print `{"error": …}` and exit 1; argparse usage errors exit 2.
K2: A decision (an item's result, an acceptance, a release go) MUST be recorded only for a `human:` actor.
