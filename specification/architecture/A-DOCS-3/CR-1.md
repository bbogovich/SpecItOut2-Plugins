---
id: A-DOCS-3.CR-1
target: A-DOCS-3
kind: clarification
version: 0.5.3
date: 2026-12-14
issue: "#14"
summary: "as built (#14): the engine is split into sio_items, sio_changes, sio_tiers, sio_build and sio_ledger beside the sio_docs.py entry point"
from: 72d74f307f39
to: 9082b1eaa63b
---

## Clauses

@ P1 edit
~ [-provides:-]{+provides, in `shared/lib/sio_build.py`:+} `build_tier`, `render_item`, `merge_history`, `diagram`, `build_site_config`, `write_site_requirements` and `write_map`
@ P2 edit
~ provides: `check_tier`{+ (`shared/lib/sio_build.py`)+}

## Files

(none)
