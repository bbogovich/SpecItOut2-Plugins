---
id: A-PLUG-8
title: Client command line
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: elements
order: 8
realizes: [F-PLUG-3]
level: module
reverse_engineered: true
hash: b65bca031545
---

P1: provides: `python -m specitout.sio config|issues|notes|docs|spec …`, one JSON document per call
U1: uses A-PLUG-3 — reached through `sio` (SpecItOut) and `vio` (VibeItOut)
K1: The client command line MUST write exactly one JSON document to standard output on every path.
