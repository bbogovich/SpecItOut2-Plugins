---
id: F-VIBE-6.CR-2
target: F-VIBE-6
kind: revision
version: 0.5.0
date: 2026-12-15
issue: "#21"
summary: dup_exclude leaves copies kept on purpose out of the duplicate count (#21)
from: 1a2b90cfcb17
to: feb0b8c29ccd
---

## Clauses

@ meta.source
- [SRC-14, SRC-16, SRC-18, SRC-21]
+ [SRC-14, SRC-16, SRC-18, SRC-21, SRC-22]
@ C3 edit
~ Its thresholds are configurable in the manifest, including larger line limits for files that are large by [-nature.-]{+nature and files left out of the duplicate count because they are copies kept on purpose.+}
@ AC7 insert after AC6
+ Two source files sharing an eight-line block give `duplicate_blocks` 0 when a `dup_exclude` glob matches one of them, and both files still count for every other signal.

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -7,2 +7,5 @@
 
+Some copies are deliberate, such as a scaffold in two project templates. The manifest names them, so the
+duplicate count shows only copies worth removing, and the threshold need not be raised.
+
 Migrated from F-LIFE-3 of the earlier definition (SRC-18), checked against the code.
```
