---
id: R-PLUG-019.CR-1
target: R-PLUG-019
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: 0327ca862aba
to: 6d65cd79b2c0
---

## Clauses

@ meta.source
- [F-PLUG-4, F-PLUG-8]
+ [F-PLUG-4, F-PLUG-8, SRC-21]
@ C8 insert after C7
+ The policy audit MUST report each skill or agent whose text uses, as an instruction, a command governed by a topic that the skill or agent does not request, naming file, command and topic.

## Files

```diff
--- /dev/null
+++ b/TC-2.md
@@ -0,0 +1,7 @@
+---
+id: TC-2
+title: Governed commands without their policy
+verifies: [C8]
+---
+
+A staged agent whose body says to run `sio-cost mark` and requests no topic governing it is reported; after adding the topic the audit prints OK. Both released plugins audit OK.
```
