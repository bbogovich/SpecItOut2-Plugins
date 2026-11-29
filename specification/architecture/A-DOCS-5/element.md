---
id: A-DOCS-5
title: Page-plan site
status: active
version: 0.2.0
rev: 0
page: ARCH.DOCS
slot: elements
order: 5
hash: 12d4a0f1338b
realizes: [F-DOCS-9]
level: module
reverse_engineered: true
---

P1: provides: `sio_pages.Site` (`build`, `check`, `coverage`) and `outline_to_nav` (`shared/lib/sio_pages.py`)
U1: uses A-DOCS-2 — the tier's items and their states
K1: The page-plan site MUST be imported only for a tier with `"pages": "plans"`.
K2: The page-plan site MUST use the Python standard library only.
