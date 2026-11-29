---
id: TC-1
title: Slots filled and stale files removed
verifies: [C1, C2, C6]
---

`VibeItOut/tests/test_vibe.py` `VibeFlow.test_07_commit_refuses_failing_check` removes `definition/features` and reruns `build`, leaving the docs worktree clean; `SpecItOut/tests/test_first_release.py` builds a tier with an item on a slot page and `check` passes. Not yet automated: the built page contains the item's heading where its slot marker was. No automated test yet.
