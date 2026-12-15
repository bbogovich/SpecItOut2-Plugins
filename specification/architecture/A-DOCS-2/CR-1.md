---
id: A-DOCS-2.CR-1
target: A-DOCS-2
kind: clarification
version: 0.5.3
date: 2026-12-14
issue: "#14"
summary: "as built (#14): the engine is split into sio_items, sio_changes, sio_tiers, sio_build and sio_ledger beside the sio_docs.py entry point"
from: 32140fa582e6
to: 89ec4a7f2c5a
---

## Clauses

@ P1 edit
~ [-provides:-]{+provides, in `shared/lib/sio_items.py`:+} `parse_fm`, `dump_fm`, `parse_clauses`, `dump_clauses`, `State`, `Item` and `state_hash`
@ P2 edit
~ provides: `clause_ops`, [-`make_cr`,-]{+`make_cr`+} [-`apply_cr`,-]{+and `apply_cr` (`shared/lib/sio_changes.py`),+} `replay` and `state_at` (an item as of a [-version)-]{+version; `shared/lib/sio_tiers.py`)+}
@ P3 edit
~ [-provides:-]{+provides, in `shared/lib/sio_tiers.py`:+} `load_project`, `load_tier`, [-`find_item`-]{+`find_item`;+} and `tracked_files`{+ (`sio_items.py`)+}

## Files

(none)
