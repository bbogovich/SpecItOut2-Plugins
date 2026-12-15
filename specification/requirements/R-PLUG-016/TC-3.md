---
id: TC-3
title: A policy load does not cover the rest of the line
verifies: [C3, C8]
---

Denied with nothing marked: `vio-policy need dependencies; vio commit 1 …` (names vibe-flow) and `sio-policy need issues-client && sio issues comment 1 …`. Allowed: `export PATH=…; sio-policy need issues-client | head -50`. A line of a load and shell preludes only (`export PATH=…; sio-policy need x`) is denied as already loaded once x is marked.

`SpecItOut/tests/test_policy_guard.py` covers these cases. A quoted text that mentions `sio-policy need x` neither exempts its command nor marks x.
