---
id: TC-3
title: Red health holds features
verifies: [C9, C10, C11]
---

With `dup_red` low enough to be red: a queued feature gives no issue and `held_by_health`; a queued bug or `refactor` issue behind it is returned; with `allow_red` the feature is returned; with green or amber health it is returned; an entry already held is returned whatever the health.
