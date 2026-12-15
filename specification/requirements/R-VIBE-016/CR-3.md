---
id: R-VIBE-016.CR-3
target: R-VIBE-016
kind: revision
version: 0.6.0
date: 2026-12-15
issue: "#21"
summary: dup_exclude leaves copies kept on purpose out of the duplicate count (#21)
from: 05ea7b7bf06b
to: 1a224266300f
---

## Clauses

@ meta.source
- [F-VIBE-6, SRC-21]
+ [F-VIBE-6, SRC-21, SRC-22]
@ C1 edit
~ `vio health` MUST use the defaults `audit_every` 10, `churn_window` 40, `churn_hot_share` 0.25, `churn_hot_min` 5, `large_file_lines` 800, `large_red` 3, `dup_window` 6, `dup_amber` 5, `dup_red` 20, `todo_amber` 25, `todo_red` 75, `test_ratio_min` 0.25, `unstable_changes` 5, `untested_amber` 1 {+`large_file_limits` `{}` +}and [-`large_file_limits`-]{+`dup_exclude`+} [-`{}`.-]{+`[]`.+}

## Files

```diff
--- a/TC-1.md
+++ b/TC-1.md
@@ -6,2 +6,2 @@
 
-`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_10_health_thresholds_from_manifest` — overriding `dup_amber`/`dup_red`, then `large_file_lines`/`large_red`/`large_file_limits` in `health.thresholds`, changes the result as configured.
+`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_10_health_thresholds_from_manifest` — overriding `dup_amber`/`dup_red`, then `large_file_lines`/`large_red`/`large_file_limits` and `dup_exclude` in `health.thresholds`, changes the result as configured.
```
