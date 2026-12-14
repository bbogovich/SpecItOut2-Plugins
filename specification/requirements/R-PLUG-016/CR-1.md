---
id: R-PLUG-016.CR-1
target: R-PLUG-016
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: ab4ca947c0fd
to: d44912ec693c
---

## Clauses

@ meta.source
- [F-PLUG-4]
+ [F-PLUG-4, SRC-21]
@ C3 edit
~ The policy guard MUST [-allow-]{+exempt+} [-a-]{+from+} [-command-]{+C2+} [-containing-]{+only the simple commands that are themselves+} `policy need …` or `policy show …` (also `policy.py`), [-except-]{+judging the rest of the command line as if they were absent, and MUST deny a command line that is only+} a `need` whose registered topics are all marked already,[- which it MUST deny-] with `Already in this context: <topics>. Do not reload; continue with the task.`
@ C8 insert after C7
+ When a command line both loads a topic and holds a command that topic governs, the policy guard MUST deny it, saying to run the load on its own, read it, then run the rest.

## Files

```diff
--- /dev/null
+++ b/TC-3.md
@@ -0,0 +1,7 @@
+---
+id: TC-3
+title: A policy load does not cover the rest of the line
+verifies: [C3, C8]
+---
+
+Denied with nothing marked: `vio-policy need dependencies; vio commit 1 …` (names vibe-flow) and `sio-policy need issues-client && sio issues comment 1 …`. Allowed: `export PATH=…; sio-policy need issues-client | head -50`. A quoted text that mentions `sio-policy need x` neither exempts its command nor marks x.
```
