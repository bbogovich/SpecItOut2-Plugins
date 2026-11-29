---
id: TC-2
title: Freshness and exit status
verifies: [C5, C7]
---

`VibeItOut/tests/test_vibe.py` `VibeFlow.test_07_commit_refuses_failing_check` (check fails, nothing committed) and every `check` in `SpecItOut/tests/test_first_release.py` (exit 0 after `build`). Not yet automated: a hand edit under `docs/` gives `differs from the source`. No automated test yet.
