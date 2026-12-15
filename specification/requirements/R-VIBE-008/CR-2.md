---
id: R-VIBE-008.CR-2
target: R-VIBE-008
kind: clarification
version: 0.5.1
date: 2026-12-14
issue: "#12"
summary: "audit (#12): clauses and test cases as built"
from: 3f93e6c61fb4
to: 439593403c72
---

## Clauses

@ C10 edit
~ When only passed-over entries are ready, `vio run next` MUST return no issue, leave the run playing, list them in [-`held_by_health`-]{+`held_by_health`,+} [-with-]{+list+} the red [-signals,-]{+signals in `signals`,+} and name `vio run play --allow-red` as the developer's [-override.-]{+override in `override`.+}

## Files

```diff
--- a/TC-3.md
+++ b/TC-3.md
@@ -7 +7,3 @@
 With `dup_red` low enough to be red: a queued feature gives no issue and `held_by_health`; a queued bug or `refactor` issue behind it is returned; with `allow_red` the feature is returned; with green or amber health it is returned; an entry already held is returned whatever the health.
+
+`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_10c_red_health_holds_features` — also checks `signals`, `override`, that the run stays playing and that health ran without the tests.
```
