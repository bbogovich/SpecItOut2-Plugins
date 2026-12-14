---
id: R-PLUG-008.CR-1
target: R-PLUG-008
kind: revision
version: 0.3.0
date: 2026-12-14
summary: "Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19)"
from: df0166787a04
to: 4c8c6e9c2d4d
---

## Clauses

@ meta.source
- [F-PLUG-8, F-PLUG-2]
+ [F-PLUG-8, F-PLUG-2, SRC-19]
@ C2 edit
~ The SpecItOut build step MUST write `agents/<name>.md` for each agent of `src/agents/registry.json`, with front matter `name`, `description`, `tools`, `model`, {+`effort`, `autoCompactWindow` (when given), +}`skills` (when given) and a `specitout` block of `plugin_version`, `stage`, `trigger`, `input` and `authority` (default `SpecItOut-End-to-End-Process P35`).
@ C10 insert after C9
+ The SpecItOut build step MUST report an agent whose `model` is not `opus`, `sonnet`, `haiku` or `fable`, whose `effort` is not `low`, `medium`, `high`, `xhigh` or `max`, or whose `autoCompactWindow` is not a whole number of at least 100000.

## Files

```diff
--- /dev/null
+++ b/TC-2.md
@@ -0,0 +1,9 @@
+---
+id: TC-2
+title: Agent model, effort and context cap
+verifies: [C2, C10]
+---
+
+`tests/test_build.py`: every agent that `gen_agents()` of `build_plugin.py` returns has `model` and `effort` in its front
+matter, and `autoCompactWindow` exactly when the registry gives it; its agent check reports an unknown model, an unknown
+effort, a missing effort and a window of 99999.
```
