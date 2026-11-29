---
title: "Architecture: Issue client"
spec_version: 0.1.0
status: draft
updated: 2026-11-29
page_id: ARCH.ISSUE
---

# Architecture: Issue client

The issue client is a standard-library Python package, `runtime/specitout/issues/`, with two front ends — the
`sio` command line (A-ISSUE-1) and a loopback HTTP server (A-ISSUE-12) — over one set of operations
(A-ISSUE-2). Those operations use a pure rules module (A-ISSUE-3), the branch store (A-ISSUE-4), a
rebuildable SQLite index (A-ISSUE-5), project resolution (A-ISSUE-6), the queue logic (A-ISSUE-7), and, for
forge projects, the REST clients (A-ISSUE-8), the two-way sync engine (A-ISSUE-9) and forge choice and
migration (A-ISSUE-10). The commit indicator (A-ISSUE-11) reads git. VibeItOut runs the same client through
a shim (A-ISSUE-13).

<!-- slot: elements -->

## Stored entities

<!-- slot: entities -->

## Decisions

<!-- slot: decisions -->

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
