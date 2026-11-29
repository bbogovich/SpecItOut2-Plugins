---
id: A-ISSUE-12
title: Issue HTTP server
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: elements
hash: 64744a39a6f8
realizes: [F-ISSUE-2]
level: module
order: 12
reverse_engineered: true
---

P1: provides: a GitHub-shaped loopback HTTP API, `python3 -m specitout.issues.server --port P --token-stdin` (`runtime/specitout/issues/server.py`)
U1: uses A-ISSUE-2 — every route is one issue operation
K1: The issue server MUST contain no issue logic.
K2: The issue server MUST open one `Context`, and so one SQLite connection, per request.
