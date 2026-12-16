---
id: A-PLUG-1.CR-2
target: A-PLUG-1
kind: correction
version: 0.7.2
date: 2026-12-16
issue: "#24"
summary: "as built (#24): the build steps share skill and agent generation, the skill check and the policy audit in build_common.py"
from: 30c00326dc2e
to: 4ec4854f042c
---

## Clauses

(none)

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -4 +4,2 @@
 `strip` removes every `scripts/build_*.py` from each staged plugin once its build step and tests have run; that is why the helper the SpecItOut and VibeItOut steps share is named `shared/scripts/build_common.py` and not otherwise.
+The build steps of SpecItOut and VibeItOut call the same helpers of that file for the steps they have in common (generating skills and agents and finding orphan agent files, the skill front-matter check, the policy audit); what differs between the plugins is passed in as parameters (#24). The built release is byte-identical to what it was before the helpers were shared.
```
