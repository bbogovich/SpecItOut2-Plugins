---
id: R-LIFE-028.CR-1
target: R-LIFE-028
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: c17b8f2531f4
to: a1e8e38ffd71
---

## Clauses

@ meta.source
- [F-LIFE-4, F-LIFE-6, SRC-18]
+ [F-LIFE-4, F-LIFE-6, SRC-18, SRC-21]
@ C6 insert after C5
+ The `versioning` policy MUST give `patch` for wording and, in a VibeItOut prototype, for corrections that bring a document in line with what is built (as built or at an audit), and `minor` for every other item added, changed in meaning or retired.
@ C7 insert after C6
+ Every command a shared policy gives MUST exist in each plugin that ships it.

## Files

```diff
--- /dev/null
+++ b/TC-2.md
@@ -0,0 +1,7 @@
+---
+id: TC-2
+title: Policies name commands that exist
+verifies: [C6, C7]
+---
+
+A build test extracts each `sio …`, `sio-docs …`, `sio-cost …`, `sio-delegate …` and `sio-policy …` command (their `vio` forms in VibeItOut) from the staged policies, skills and agents and checks its verb, and the options it names, against that plugin's parsers. Before the fix it fails on `vio config set`, `vio plan`, `vio issues create --milestone` and `sio config --set-token`.
```
