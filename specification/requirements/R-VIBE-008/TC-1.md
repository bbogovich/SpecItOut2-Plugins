---
id: TC-1
title: Dependency order and a held issue
verifies: [C4, C5]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_03_issues_and_run_control` — with #2 depending on #1, `next` returns issue 1; after an interrupt and a resumed play, `next` returns `held: true`.
