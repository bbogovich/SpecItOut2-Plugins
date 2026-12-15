---
id: A-DOCS-4
title: Tier graph
status: active
version: 0.5.3
rev: 1
page: ARCH.DOCS
slot: elements
order: 4
hash: 8f2cf55d72ce
realizes: [F-DOCS-6, F-DOCS-7]
level: module
reverse_engineered: true
refs: [A-DOCS-2]
---

P1: provides: `upstream_tiers`, `upstream_index`, `current_pins` and `pins_of` (`shared/lib/sio_tiers.py`), `suspects_of` and `repin_item` (`shared/lib/sio_docs.py`)
P2: provides, in `shared/lib/sio_build.py`: `requires_order`, `requires_cycles` and `required_by`
U1: uses A-DOCS-2 — load upstream tiers and replay items to a pin
K1: An upstream tier in another repository MUST be read there, never copied.
D1: owns: the derived `pins` key of every item
