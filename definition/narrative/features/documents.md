---
title: "Features: Documents tool (sio-docs)"
def_version: 0.1.0
status: draft
updated: 2026-11-29
page_id: FEAT.DOCS
---

# Features: Documents tool (sio-docs)

The documents tool (`sio-docs` in SpecItOut, `vio-docs` in VibeItOut) keeps a project's definition, design and
specification as **items**: one folder per feature, requirement, element, entity, decision or design object, with
numbered clauses an agent reads and a `prose.md` people read. Every change to a released item is a recorded,
replayable change record; a release gives the tier its next version; the site is compiled from the items and
checked against them. Around that core sit the reading commands (`show`, `changes`, `locate`, `order`), suspect
tracking across tiers, the design tier built from page plans, the implementation ledger, and the `sio spec` and
`sio docs page` clients that read published sites.

The features were written after the code (`reverse_engineered`); several carry forward features of the earlier
definition of the format (SRC-18).

<!-- slot: features -->

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
