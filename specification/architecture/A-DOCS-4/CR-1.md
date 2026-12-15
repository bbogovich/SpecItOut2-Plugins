---
id: A-DOCS-4.CR-1
target: A-DOCS-4
kind: clarification
version: 0.5.3
date: 2026-12-14
issue: "#14"
summary: "as built (#14): the engine is split into sio_items, sio_changes, sio_tiers, sio_build and sio_ledger beside the sio_docs.py entry point"
from: 00e2e748edda
to: 8f2cf55d72ce
---

## Clauses

@ P1 edit
~ provides: `upstream_tiers`, `upstream_index`, [-`current_pins`,-]{+`current_pins`+} [-`pins_of`,-]{+and `pins_of` (`shared/lib/sio_tiers.py`),+} `suspects_of` and `repin_item`{+ (`shared/lib/sio_docs.py`)+}
@ P2 edit
~ [-provides:-]{+provides, in `shared/lib/sio_build.py`:+} `requires_order`, `requires_cycles` and `required_by`

## Files

(none)
