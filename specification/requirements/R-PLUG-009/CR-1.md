---
id: R-PLUG-009.CR-1
target: R-PLUG-009
kind: revision
version: 0.3.0
date: 2026-12-14
summary: "Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19)"
from: f31e7774c26c
to: 10e029a91537
---

## Clauses

@ meta.source
- [F-PLUG-8, F-PLUG-2]
+ [F-PLUG-8, F-PLUG-2, SRC-19]
@ C3 edit
~ The VibeItOut build step MUST generate skills with `src/skills.py` and agents from `src/agents/registry.json`, each agent with{+ `model`, `effort`, `autoCompactWindow` (when given) and+} a `vibeitout` block (`plugin_version`, `role`, `input`), the marker naming `scripts/build_vibeitout.py`, and a `vio-policy show …` section when it names policies.
@ C8 insert after C7
+ The VibeItOut build step MUST report the same agent problems as the SpecItOut build step (R-PLUG-008.C10).

## Files

```diff
--- /dev/null
+++ b/TC-2.md
@@ -0,0 +1,9 @@
+---
+id: TC-2
+title: Agent model, effort and context cap
+verifies: [C3, C8]
+---
+
+`tests/test_build.py`: every agent that `gen_agents()` of `build_vibeitout.py` returns has `model` and `effort` in its front
+matter, and `autoCompactWindow` exactly when the registry gives it; its agent check reports an unknown model, an unknown
+effort, a missing effort and a window of 99999.
```
