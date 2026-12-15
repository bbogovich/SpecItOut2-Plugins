---
id: A-PLUG-1.CR-1
target: A-PLUG-1
kind: revision
version: 0.5.8
date: 2026-12-14
issue: "#18"
summary: "as built (#18): the plugin build steps share shared/scripts/build_common.py; the one front-matter difference is a parameter"
from: faabd23d96e6
to: 30c00326dc2e
---

## Clauses

@ K3 insert after K2
+ The release builder MUST NOT ship any `scripts/build_*.py` of a staged plugin, including the shared `build_common.py`.

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -3 +3,2 @@
 plugin's copy of shared/ (`COMMANDS`).
+`strip` removes every `scripts/build_*.py` from each staged plugin once its build step and tests have run; that is why the helper the SpecItOut and VibeItOut steps share is named `shared/scripts/build_common.py` and not otherwise.
```
