---
id: A-DOCS-4
title: Tier graph
status: active
version: 0.2.0
rev: 0
page: ARCH.DOCS
slot: elements
order: 4
hash: 00e2e748edda
realizes: [F-DOCS-6, F-DOCS-7]
level: module
reverse_engineered: true
---

P1: provides: `upstream_tiers`, `upstream_index`, `current_pins`, `pins_of`, `suspects_of` and `repin_item`
P2: provides: `requires_order`, `requires_cycles` and `required_by`
U1: uses A-DOCS-2 — load upstream tiers and replay items to a pin
K1: An upstream tier in another repository MUST be read there, never copied.
D1: owns: the derived `pins` key of every item
<!-- file: prose.md -->
Citations between items and tiers: what cites what, and what changed since.
