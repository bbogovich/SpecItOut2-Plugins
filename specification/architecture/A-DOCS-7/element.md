---
id: A-DOCS-7
title: Docs-page client
status: active
version: 0.2.0
rev: 0
page: ARCH.DOCS
slot: elements
order: 7
hash: 2afe82b01d86
realizes: [F-DOCS-11]
level: module
reverse_engineered: true
---

P1: provides: `sio docs page` (`runtime/specitout/docs/client.py`)
U1: uses A-DOCS-6 — front-matter and fenced-code parsing
K1: The docs-page client MUST read through git (`rev-parse`, `cat-file`, `show`) without a checkout.
