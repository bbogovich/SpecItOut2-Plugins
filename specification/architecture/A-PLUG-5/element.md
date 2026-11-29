---
id: A-PLUG-5
title: Delegation runner
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: elements
order: 5
realizes: [F-PLUG-5]
level: module
reverse_engineered: true
hash: 18ba8c5a299f
---

P1: provides: `sio-delegate list|which|model|run|status|wait|answer|runs`
U1: uses A-PLUG-6 — the configuration reader, project root and costs path, and the cost record it appends
U2: uses M-PLUG-4 — one run folder per external run
K1: The delegation runner MUST give an external delegate write access only to its run folder.
K2: The delegation runner MUST NOT block on a delegate's question: it ends the run `needs-input`.
D1: owns: `.specitout/delegations/`
