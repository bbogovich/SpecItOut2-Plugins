---
id: A-VIBE-2
title: vio dispatcher (bin/vio)
status: active
version: 0.2.0
rev: 0
page: ARCH.VIBE
slot: elements
order: 2
realizes: [F-VIBE-10]
level: module
reverse_engineered: true
hash: ef45887e0762
---

P1: provides: `vio <verb> …`, the one command of the plugin's `bin/`
U1: uses A-VIBE-1 — `run`, `commit`, `health`, `graduate`, `init --layout prototype`
U2: uses the shared scripts `scripts/lifecycle.py`, `scripts/templates.py` and `scripts/issues.py` (the issue client) — every other verb
K1: The dispatcher MUST be a POSIX shell script that only routes; it MUST NOT parse or check arguments beyond the verb and the prototype layout.
