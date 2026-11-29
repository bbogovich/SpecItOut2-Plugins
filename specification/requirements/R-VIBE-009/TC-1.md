---
id: TC-1
title: State and queue counts
verifies: [C1, C2]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_03_issues_and_run_control` — `status` reports `state: "stopped"` before play, and `queue["in-progress"]: 1` while issue 1 is held.
