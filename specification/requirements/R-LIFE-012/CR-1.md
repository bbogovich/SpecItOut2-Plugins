---
id: R-LIFE-012.CR-1
target: R-LIFE-012
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: 90dfec4309f0
to: 7fa5307ab195
---

## Clauses

@ meta.source
- [F-LIFE-4, SRC-18]
+ [F-LIFE-4, SRC-18, SRC-21]
@ C2 edit
~ The review policy MUST be {+taken for each tier holding a pending record or a new item, from +}the manifest's [-`review.specify`,-]{+`review.define` (definition), `review.design` (design) or `review.specify` (specification),+} else `review.default`, else `auto` for the presets `full-automatic` and `prototype` and `required` [-otherwise.-]{+otherwise; when several tiers are pending, the strictest (`required` before `auto` before `none`) MUST hold.+}

## Files

```diff
--- /dev/null
+++ b/TC-2.md
@@ -0,0 +1,7 @@
+---
+id: TC-2
+title: The gate of the tier that changes
+verifies: [C2, C3]
+---
+
+With `review: {preset: standard, specify: auto}`, an unapproved definition change is refused and a specification change applies; with `full-automatic` and `define: required`, the definition change is refused; a change holding both is refused.
```
