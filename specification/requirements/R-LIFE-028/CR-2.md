---
id: R-LIFE-028.CR-2
target: R-LIFE-028
kind: revision
version: 0.5.0
date: 2026-12-14
summary: Topics cost and forge (SRC-21)
from: a1e8e38ffd71
to: 83b372712050
---

## Clauses

@ C8 insert after C7
+ The shared topic `cost` MUST hold the rules on marking and recording token cost, and the shared topic `forge` the rules on choosing a forge and on forge sync; the topics `delegation` and `issues-client` MUST refer to them and not repeat them.

## Files

```diff
--- a/TC-2.md
+++ b/TC-2.md
@@ -3,5 +3,5 @@
 title: Policies name commands that exist
-verifies: [C6, C7]
+verifies: [C6, C7, C8]
 ---
 
-A build test extracts each `sio …`, `sio-docs …`, `sio-cost …`, `sio-delegate …` and `sio-policy …` command (their `vio` forms in VibeItOut) from the staged policies, skills and agents and checks its verb, and the options it names, against that plugin's parsers. Before the fix it fails on `vio config set`, `vio plan`, `vio issues create --milestone` and `sio config --set-token`.
+A build test extracts each `sio …`, `sio-docs …`, `sio-cost …`, `sio-delegate …` and `sio-policy …` command (their `vio` forms in VibeItOut) from the staged policies, skills and agents and checks its verb, and the options it names, against that plugin's parsers. Before the fix it fails on `vio config set`, `vio plan`, `vio issues create --milestone` and `sio config --set-token`. `sio-policy show cost` and `show forge` print those rules; the policy audit finds no sentence stated twice.
```
