---
id: A-DOCS-1.CR-1
target: A-DOCS-1
kind: clarification
version: 0.5.3
date: 2026-12-14
issue: "#14"
summary: "as built (#14): the engine is split into sio_items, sio_changes, sio_tiers, sio_build and sio_ledger beside the sio_docs.py entry point"
from: 9c15d1a9fd24
to: 12548ad717cf
---

## Clauses

@ P1 replace
- provides: the launchers `sio-docs` (SpecItOut) and `vio-docs` (VibeItOut), which run `shared/lib/sio_docs.py` with `--root <project>` (default `.`)
+ provides: the launchers `sio-docs` (SpecItOut) and `vio-docs` (VibeItOut), which run `shared/lib/sio_docs.py` (the entry point: the authoring, release, reading and promote commands, the ledger dispatch, the parser and `main`; it imports the other modules and re-exports their public names for importers such as `lifecycle.py` and `promote.py`) with `--root <project>` (default `.`)
@ K3 insert after K2
+ `sio_docs.py` MUST stay the only file the launchers run, and the sibling modules MUST import one another without cycles (`sio_items`, `sio_changes`, `sio_tiers`, `sio_build`, `sio_ledger`, `sio_docs`, in that order).

## Files

(none)
