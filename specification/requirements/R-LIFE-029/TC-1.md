---
id: TC-1
title: Init writes the pack
verifies: [C1, C2]
---

`SpecItOut/tests/test_init_design.py`: `sio init … --design yes --apply` writes `"mockups": {"pack": "base"}` in the design tier entry and no `mockups` in `sdd.json`; with `--mockup-pack fluent`, `fluent`; `--mockup-pack fluent --design no` and `--mockup-pack "Bad Pack"` are refused with nothing written. `VibeItOut/tests/test_vibe.py`: the same for `vio init --layout prototype`, and `sio-docs check` passes in the new docs worktree.
