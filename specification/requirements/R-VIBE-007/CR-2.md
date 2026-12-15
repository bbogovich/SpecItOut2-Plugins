---
id: R-VIBE-007.CR-2
target: R-VIBE-007
kind: clarification
version: 0.5.1
date: 2026-12-14
issue: "#12"
summary: "audit (#12): clauses and test cases as built"
from: 4100f55ee550
to: 3f01aa9b8d08
---

## Clauses

@ C9 insert after C8
+ `vio run` MUST refuse `--allow-red` with any operation other than `play` as a usage error (exit 2).

## Files

```diff
--- a/TC-4.md
+++ b/TC-4.md
@@ -3,5 +3,7 @@
 title: Override for one run
-verifies: [C8]
+verifies: [C8, C9]
 ---
 
-`play --allow-red` shows `allow_red` in `run status`; a pause and play keep it; after a stop with nothing held, a plain `play` starts a new run without it.
+`play --allow-red` shows `allow_red` in `run status`; a pause and play keep it; after a stop with nothing held, a plain `play` starts a new run without it; `pause --allow-red` is a usage error.
+
+`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_10c_red_health_holds_features`.
```
