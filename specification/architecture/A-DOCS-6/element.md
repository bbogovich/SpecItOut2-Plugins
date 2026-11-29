---
id: A-DOCS-6
title: Specification client
status: active
version: 0.2.0
rev: 0
page: ARCH.DOCS
slot: elements
order: 6
hash: b816a70358f7
realizes: [F-DOCS-11]
level: module
reverse_engineered: true
---

P1: provides: `sio spec version|changes|pages|page|requirement|search|references` (`runtime/specitout/spec/client.py`, dispatched by `runtime/specitout/sio.py`)
K1: The specification client MUST read a specification's compiled `docs/`, never its Tier A.
K2: The specification client MUST return summaries without page bodies, except for `page` and `requirement`.
