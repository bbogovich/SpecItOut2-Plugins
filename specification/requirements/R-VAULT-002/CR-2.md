---
id: R-VAULT-002.CR-2
target: R-VAULT-002
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: 2ad38b0d5c95
to: 66e9f3aad916
---

## Clauses

@ meta.source
- [F-VAULT-1, F-REF-2]
+ [F-VAULT-1, F-REF-2, SRC-21]
@ C12 insert after C11
+ No SIO-Vault skill or agent may call a command or cite a policy that SIO-Vault does not ship, or carry a plugin version other than the one released.

## Files

```diff
--- /dev/null
+++ b/TC-4.md
@@ -0,0 +1,7 @@
+---
+id: TC-4
+title: SIO-Vault stands alone
+verifies: [C12]
+---
+
+The build's check of the staged SIO-Vault finds no `sio-delegate`, `vio-delegate` or `agent-contract` in its skills and agents, and no `plugin_version` that differs from `plugin.json`.
```
