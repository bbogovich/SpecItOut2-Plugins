---
id: R-VIBE-015.CR-2
target: R-VIBE-015
kind: editorial
version: 0.5.1
date: 2026-12-14
issue: "#12"
summary: "audit (#12): test cases name the tests that verify them"
from: 90dfa7088497
to: ed187e700af3
---

## Clauses

(none)

## Files

```diff
--- a/TC-4.md
+++ b/TC-4.md
@@ -7 +7,3 @@
 Suspects alone: `audit_due` false. Amber code signals and no audit yet: true; after `--mark-audit` with the same signals: false; when they turn red: true. Ten issues since the audit: true.
+
+`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_10b_audit_due_follows_code_status_and_cadence` — covers each case, with `audit_every` set to 1 for the cadence.
```
