---
id: R-PLUG-017.CR-1
target: R-PLUG-017
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: be6a91ec4893
to: 2b684254d814
---

## Clauses

@ meta.source
- [F-PLUG-4]
+ [F-PLUG-4, SRC-21]
@ C6 edit
~ An edit to a file outside `.specitout/`, `.claude/`, `docs/`, `spec/`, `definition/`, [-`site/`-]{+`site/`, the folder of any tier named in `.specitout/docs.json`+} and the top-level `*.md` files MUST also require every topic in `implementation.profiles` of `.specitout/sdd.json`.

## Files

```diff
--- /dev/null
+++ b/TC-3.md
@@ -0,0 +1,7 @@
+---
+id: TC-3
+title: Tier folders ask for no profile
+verifies: [C6]
+---
+
+With profiles in the manifest and a `design` tier in `.specitout/docs.json`, an edit to `design/narrative/x.md` names no `impl-*` topic; an edit to `src/x.py` names them.
```
