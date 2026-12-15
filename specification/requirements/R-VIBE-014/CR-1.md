---
id: R-VIBE-014.CR-1
target: R-VIBE-014
kind: revision
version: 0.6.0
date: 2026-12-15
issue: "#21"
summary: dup_exclude leaves copies kept on purpose out of the duplicate count (#21)
from: f5729284f25d
to: 3fd80d2bee93
---

## Clauses

@ meta.source
- [F-VIBE-6]
+ [F-VIBE-6, SRC-22]
@ C10 insert after C9
+ A source file whose path matches a `dup_exclude` glob, by the same matching as `large_file_limits`, MUST be left out of the duplicate count of C5 and its examples.
@ C11 insert after C10
+ A source file matching a `dup_exclude` glob MUST still count for every other signal.

## Files

```diff
--- /dev/null
+++ b/TC-4.md
@@ -0,0 +1,7 @@
+---
+id: TC-4
+title: Excluded files leave only the duplicate count
+verifies: [C10, C11]
+---
+
+`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_10_health_thresholds_from_manifest` — with two source files sharing an eight-line block, `dup_exclude` naming one of them gives `duplicate_blocks` 0 and empty `duplicate_examples`; a glob matching neither leaves the count unchanged; the excluded file still counts in `tests.source_files` and, over its limit, in `large_files`.
--- a/prose.md
+++ b/prose.md
@@ -2 +2,4 @@
 so they work for any prototype. Only these code signals can turn health red (ADR-VIBE-3).
+
+`dup_exclude` is for copies kept on purpose. An excluded file is not compared at all, so a copy of its text in
+a file that is not excluded is not counted either: keep the globs narrow.
```
