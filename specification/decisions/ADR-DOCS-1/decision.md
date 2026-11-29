---
id: ADR-DOCS-1
title: Flat front matter and a standard-library tool
status: active
version: 0.2.0
rev: 0
page: ARCH.DOCS
slot: decisions
order: 1
hash: 318c65888a03
reverse_engineered: true
---

D1: Item front matter is a flat subset of YAML — scalars and one-line lists — read and written by the tool itself, which uses the Python standard library only.
O1: rejected: full YAML through a library — a dependency wherever the tool runs, and nested structures an agent could write but the tool could misread.
C1: Nested configuration (a tier's collections) lives in `.specitout/docs.json`, never in items.
