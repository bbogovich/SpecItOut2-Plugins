---
id: R-LIFE-012.CR-2
target: R-LIFE-012
kind: editorial
version: 0.5.1
date: 2026-12-14
issue: "#12"
summary: "audit (#12): test cases name the tests that verify them"
from: 7fa5307ab195
to: 9b4f9be1c266
---

## Clauses

(none)

## Files

```diff
--- a/TC-2.md
+++ b/TC-2.md
@@ -7 +7,3 @@
 With `review: {preset: standard, specify: auto}`, an unapproved definition change is refused and a specification change applies; with `full-automatic` and `define: required`, the definition change is refused; a change holding both is refused.
+
+`SpecItOut/tests/test_change_gate.py` — checks the policy taken per tier and for a mixed change, and that `sio change apply` refuses an unapproved definition change under `specify: auto` with `#<n> is not approved`.
```
