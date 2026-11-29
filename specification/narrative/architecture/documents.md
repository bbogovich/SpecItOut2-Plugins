---
title: "Architecture: Documents tool (sio-docs)"
spec_version: 0.1.0
status: draft
updated: 2026-11-29
page_id: ARCH.DOCS
---

# Architecture: Documents tool (sio-docs)

The documents tool is one standard-library module, `shared/lib/sio_docs.py`, with `shared/lib/sio_pages.py` for
tiers built from page plans; the `sio` runtime adds two read-only clients. The elements below divide the module by
responsibility: the command line (A-DOCS-1), the item engine (A-DOCS-2), the site compiler and checker
(A-DOCS-3), the tier graph (A-DOCS-4), the page-plan site (A-DOCS-5), and the specification and docs-page
clients (A-DOCS-6, A-DOCS-7). The stored entities are the item folder, the change record, the change set, the
configuration `.specitout/docs.json` and the ledger record.

<!-- slot: elements -->

## Stored entities

<!-- slot: entities -->

## Decisions

<!-- slot: decisions -->

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
