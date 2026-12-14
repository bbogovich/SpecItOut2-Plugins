---
id: R-VIBE-015.CR-1
target: R-VIBE-015
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: f5389dc42c34
to: 90dfa7088497
---

## Clauses

@ meta.source
- [F-VIBE-6]
+ [F-VIBE-6, SRC-21]
@ C4 edit
~ `suspects` MUST be the count `vio-docs suspects` reports, or null when there is no docs worktree or no count; any suspect MUST [-be-]{+make `status`+} amber.
@ C9 insert after C8
+ `audit_due` MUST be true when `since_audit` has reached `audit_every`, or when `code_status` is worse than the one the last audit recorded (green when there was none); the signals of C4, C5 and C6 MUST NOT make it true.

## Files

```diff
--- /dev/null
+++ b/TC-4.md
@@ -0,0 +1,7 @@
+---
+id: TC-4
+title: When an audit is due
+verifies: [C9]
+---
+
+Suspects alone: `audit_due` false. Amber code signals and no audit yet: true; after `--mark-audit` with the same signals: false; when they turn red: true. Ten issues since the audit: true.
```
