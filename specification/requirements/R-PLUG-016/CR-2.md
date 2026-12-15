---
id: R-PLUG-016.CR-2
target: R-PLUG-016
kind: clarification
version: 0.5.1
date: 2026-12-14
issue: "#12"
summary: "audit (#12): clauses and test cases as built"
from: d44912ec693c
to: 5cd7219434ce
---

## Clauses

@ C3 edit
~ The policy guard MUST exempt from C2 only the simple commands that are themselves `policy need …` or `policy show …` (also `policy.py`), judging the rest of the command line as if they were absent, and MUST deny a command line that is only a [-`need`-]{+`need`, together with shell preludes (`export`, `cd`, `set`, a variable assignment, `:` or `true`),+} whose registered topics are all marked already, with `Already in this context: <topics>. Do not reload; continue with the task.`

## Files

```diff
--- a/TC-3.md
+++ b/TC-3.md
@@ -6,2 +6,4 @@
 
-Denied with nothing marked: `vio-policy need dependencies; vio commit 1 …` (names vibe-flow) and `sio-policy need issues-client && sio issues comment 1 …`. Allowed: `export PATH=…; sio-policy need issues-client | head -50`. A quoted text that mentions `sio-policy need x` neither exempts its command nor marks x.
+Denied with nothing marked: `vio-policy need dependencies; vio commit 1 …` (names vibe-flow) and `sio-policy need issues-client && sio issues comment 1 …`. Allowed: `export PATH=…; sio-policy need issues-client | head -50`. A line of a load and shell preludes only (`export PATH=…; sio-policy need x`) is denied as already loaded once x is marked.
+
+`SpecItOut/tests/test_policy_guard.py` covers these cases. A quoted text that mentions `sio-policy need x` neither exempts its command nor marks x.
```
