---
id: R-VAULT-002.CR-3
target: R-VAULT-002
kind: editorial
version: 0.5.1
date: 2026-12-14
issue: "#12"
summary: "audit (#12): test cases name the tests that verify them"
from: 66e9f3aad916
to: cceb74f79a95
---

## Clauses

(none)

## Files

```diff
--- a/TC-4.md
+++ b/TC-4.md
@@ -6,2 +6,2 @@
 
-The build's check of the staged SIO-Vault finds no `sio-delegate`, `vio-delegate` or `agent-contract` in its skills and agents, and no `plugin_version` that differs from `plugin.json`.
+The build's check of the staged SIO-Vault finds no `sio-policy`, `sio-delegate`, `vio-delegate` or `agent-contract` in its skills and agents, and no `plugin_version` that differs from `plugin.json`.
```
