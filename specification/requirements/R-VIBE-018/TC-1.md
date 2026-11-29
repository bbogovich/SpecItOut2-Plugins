---
id: TC-1
title: Dry run, tags and refusals after freezing
verifies: [C1, C3, C4, C6]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_12_graduate_freeze` — the dry run creates no tag; `--apply --known-gap "no offline mode"` creates `proto-v0.1.0`, `proto-v0.1.0-docs` (on the docs HEAD) and, with an issues branch, `proto-v0.1.0-issues`, and reports the known gap; then `vio run play` and a second `--freeze --apply` exit 1.
