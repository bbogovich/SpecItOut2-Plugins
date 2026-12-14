---
id: R-PLUG-003.CR-1
target: R-PLUG-003
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: 14fd5a205afe
to: 3fecedf5c00e
---

## Clauses

@ meta.source
- [F-PLUG-2]
+ [F-PLUG-2, SRC-21]
@ C6 edit
~ SpecItOut's stage MUST receive the shared files [-unchanged.-]{+without any command renaming.+}
@ C7 insert after C6
+ In a shared Markdown file, a passage between the lines `<!-- only: specitout -->` or `<!-- only: vibeitout -->` and `<!-- /only -->` MUST be shipped only in the named plugin, without the marker lines; an unknown name, a nested or an unclosed passage MUST fail staging.

## Files

```diff
--- /dev/null
+++ b/TC-3.md
@@ -0,0 +1,7 @@
+---
+id: TC-3
+title: Passages for one plugin
+verifies: [C6, C7]
+---
+
+A shared policy with one passage for each plugin is staged with only its own passage and no marker line; an unclosed or misnamed marker fails the build with the file's name.
--- a/prose.md
+++ b/prose.md
@@ -3 +3,2 @@
 Policy guard patterns such as `\bsio-docs\s+release\b` become `\bvio-docs\s+release\b`.
+Shared policies state what both plugins share; what holds for one process only sits in a marked passage.
```
