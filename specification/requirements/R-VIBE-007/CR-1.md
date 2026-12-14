---
id: R-VIBE-007.CR-1
target: R-VIBE-007
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: 0197d724535b
to: 4100f55ee550
---

## Clauses

@ meta.source
- [F-VIBE-4]
+ [F-VIBE-4, SRC-21]
@ C8 insert after C7
+ `vio run play --allow-red` MUST record `allow_red: true` in the run state for that run id and report it; a new run id MUST start without it.

## Files

```diff
--- /dev/null
+++ b/TC-4.md
@@ -0,0 +1,7 @@
+---
+id: TC-4
+title: Override for one run
+verifies: [C8]
+---
+
+`play --allow-red` shows `allow_red` in `run status`; a pause and play keep it; after a stop with nothing held, a plain `play` starts a new run without it.
```
