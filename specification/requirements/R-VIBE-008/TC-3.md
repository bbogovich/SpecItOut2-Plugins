---
id: TC-3
title: Red health holds features
verifies: [C9, C10, C11]
---

With `dup_red` low enough to be red: a queued feature gives no issue and `held_by_health`; a queued bug or `refactor` issue behind it is returned; with `allow_red` the feature is returned; with green or amber health it is returned; an entry already held is returned whatever the health.

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_10c_red_health_holds_features` — also checks `signals`, `override`, that the run stays playing and that health ran without the tests.
