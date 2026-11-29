---
id: TC-1
title: Apply and configuration
verifies: [C3, C4, C5, C6, C7, C9, C10]
---

`SpecItOut/tests/test_init_design.py`: every `<layout>: init applied` case checks `"applied"`; `consolidated: docs.json tiers`, `consolidated:
design section from the outline` (one nav with a `Design` section) and `<label>: sio-docs check` (the built site
passes). `SpecItOut/tests/test_init_layouts.py`: `custom: check <repo>`. The manifest keys and the starting versions are checked by reading
`.specitout/sdd.json` and each `VERSION` after `init applied`; no automated test asserts `specVersion: null` yet.
