---
id: A-PLUG-2.CR-2
target: A-PLUG-2
kind: correction
version: 0.7.2
date: 2026-12-16
issue: "#24"
summary: "as built (#24): the build steps share skill and agent generation, the skill check and the policy audit in build_common.py"
from: 5524f99b2f05
to: 0cdf355925f1
---

## Clauses

@ U3 edit
~ uses `shared/scripts/build_common.py` — the helpers the SpecItOut and VibeItOut steps share (front matter, [-agent-]{+generating+} [-generation,-]{+skills and agents with the orphan-agent check,+} agent checks, {+skill front-matter check with optional word budgets or line limit, +}runtime [-bundle)-]{+bundle, policy audit)+}

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -2,3 +2,3 @@
 and skills; SIO-Vault's bundles only the vault's part of the runtime.
-The two scripts keep only what differs: the agent front-matter block and policy-loading text, the skill checks and
+The two scripts keep only what differs: the agent front-matter block and policy-loading text, the skill budgets (VibeItOut's word budgets, SpecItOut's line limit) and
 the smoke tests. What they share is `shared/scripts/build_common.py`, staged into both plugins and removed from them
```
