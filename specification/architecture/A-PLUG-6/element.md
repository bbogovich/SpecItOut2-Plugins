---
id: A-PLUG-6
title: Cost recorder
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: elements
order: 6
realizes: [F-PLUG-6]
level: module
reverse_engineered: true
hash: bcbec4df3cdf
---

P1: provides: `sio-cost mark|record|session|report`
P2: provides: `config()`, `find_root(dir)`, `costs_path(root)` and `KEYS` for the delegation runner
U1: uses M-PLUG-5 — the records it appends and reports
U2: uses A-PLUG-8 — `bin/sio issues comment` for `--comment`
K1: The cost recorder MUST NOT store state between calls; marks are read back from the transcript.
D1: owns: the costs file (`.specitout/costs.jsonl` or the ledger's `costs` path) and the generated `index.md` beside it
