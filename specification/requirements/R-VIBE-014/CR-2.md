---
id: R-VIBE-014.CR-2
target: R-VIBE-014
kind: revision
version: 0.7.0
date: 2026-12-15
issue: "#21"
summary: import lines are not duplicated code (#21)
from: 3fd80d2bee93
to: 03876bb674b4
---

## Clauses

@ meta.source
- [F-VIBE-6, SRC-22]
+ [F-VIBE-6, SRC-22, SRC-23]
@ C12 insert after C11
+ An import line MUST NOT be a meaningful line of C5: a line that, whitespace trimmed, is a one-line `import …`, `from … import …`, `#include …`, `#import …`, `@import …`, `using <name>;` or `use <path>;` statement.

## Files

```diff
--- /dev/null
+++ b/TC-5.md
@@ -0,0 +1,7 @@
+---
+id: TC-5
+title: Import lines are not duplicated code
+verifies: [C12]
+---
+
+`VibeItOut/tests/test_vibe.py`: two source files sharing only eight import lines give `duplicate_blocks` 0; the same files sharing eight lines of code give 2; a unit check of each form in C12 (Python, JavaScript, C, C#, Rust, CSS), and of lines that are not imports (`important = 1`, `using (var f = Open())`, `user = load()`), tells them apart.
--- a/prose.md
+++ b/prose.md
@@ -5 +5,5 @@
 a file that is not excluded is not counted either: keep the globs narrow.
+
+Files that use the same libraries begin with the same import lines; that is no copy worth removing, so import
+lines are skipped before runs are compared. The rule reads one line at a time: the inner lines of an import
+list spread over several lines still count.
```
