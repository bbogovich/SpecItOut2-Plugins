---
id: R-PLUG-015.CR-1
target: R-PLUG-015
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: 019470bb0148
to: af8c16a535ee
---

## Clauses

@ meta.source
- [F-PLUG-4]
+ [F-PLUG-4, SRC-21]
@ C7 insert after C6
+ The name `profiles` in `need` and `show` MUST stand for the topics in `implementation.profiles` of the project's `.specitout/sdd.json` (none when there are none), in the printed text and in the marks.

## Files

```diff
--- /dev/null
+++ b/TC-3.md
@@ -0,0 +1,7 @@
+---
+id: TC-3
+title: Profiles by one name
+verifies: [C7]
+---
+
+In a project whose manifest names `impl-common` and `impl-headless`, `show profiles` prints both and the post-tool hook marks both; without profiles it prints nothing and exits 0.
```
