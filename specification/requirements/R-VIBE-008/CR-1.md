---
id: R-VIBE-008.CR-1
target: R-VIBE-008
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: a98c047112bc
to: 3f93e6c61fb4
---

## Clauses

@ meta.source
- [F-VIBE-4]
+ [F-VIBE-4, SRC-21]
@ C9 insert after C8
+ While `code_status` (R-VIBE-016) is red and the run lacks `allow_red`, `vio run next` MUST pass over each ready waiting entry whose issue has type `feature` without the label `refactor`, and return the next one that is a bug or a refactor.
@ C10 insert after C9
+ When only passed-over entries are ready, `vio run next` MUST return no issue, leave the run playing, list them in `held_by_health` with the red signals, and name `vio run play --allow-red` as the developer's override.
@ C11 insert after C10
+ `vio run next` MUST compute health only when the entry it would return is such a feature, and MUST NOT run the project's tests for it.

## Files

```diff
--- /dev/null
+++ b/TC-3.md
@@ -0,0 +1,7 @@
+---
+id: TC-3
+title: Red health holds features
+verifies: [C9, C10, C11]
+---
+
+With `dup_red` low enough to be red: a queued feature gives no issue and `held_by_health`; a queued bug or `refactor` issue behind it is returned; with `allow_red` the feature is returned; with green or amber health it is returned; an entry already held is returned whatever the health.
--- a/prose.md
+++ b/prose.md
@@ -2 +2,2 @@
 issue waits for a person, since the runner cannot see that project's queue.
+A red prototype is cleaned up before it grows. Only the developer overrides that, for one run.
```
