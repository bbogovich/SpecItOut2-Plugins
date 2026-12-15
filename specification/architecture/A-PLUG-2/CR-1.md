---
id: A-PLUG-2.CR-1
target: A-PLUG-2
kind: revision
version: 0.5.8
date: 2026-12-14
issue: "#18"
summary: "as built (#18): the plugin build steps share shared/scripts/build_common.py; the one front-matter difference is a parameter"
from: 04126d676262
to: 5524f99b2f05
---

## Clauses

@ U3 insert after U2
+ uses `shared/scripts/build_common.py` — the helpers the SpecItOut and VibeItOut steps share (front matter, agent generation, agent checks, runtime bundle)
@ K3 insert after K2
+ A plugin's generated agents and skills MUST NOT change when a helper they share is moved or changed, unless the plugin's own sources change.

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -2 +2,7 @@
 and skills; SIO-Vault's bundles only the vault's part of the runtime.
+The two scripts keep only what differs: the agent front-matter block and policy-loading text, the skill checks and
+the smoke tests. What they share is `shared/scripts/build_common.py`, staged into both plugins and removed from them
+with the build scripts, so it is never shipped; SIO-Vault's script is standalone and takes nothing from it. Where the
+plugins differ in a shared step the difference is a parameter, not a silent unification: SpecItOut's agents JSON-quote
+nested front-matter lists and strings with a colon (`quote_nested`), VibeItOut's do not; VibeItOut's runtime bundle
+rewrites the command names its messages quote, with a function its own script spells (`rewrite`), and leaves out `mcp` (`skip`).
```
