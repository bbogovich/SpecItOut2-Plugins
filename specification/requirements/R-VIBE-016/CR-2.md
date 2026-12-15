---
id: R-VIBE-016.CR-2
target: R-VIBE-016
kind: editorial
version: 0.5.1
date: 2026-12-14
issue: "#12"
summary: "audit (#12): test cases name the tests that verify them"
from: c1297eab15db
to: 05ea7b7bf06b
---

## Clauses

(none)

## Files

```diff
--- a/TC-4.md
+++ b/TC-4.md
@@ -7 +7,3 @@
 The result carries `code_status` and `audit_due`; one suspect with clean code gives `status` amber and `code_status` green; `--mark-audit` records `code_status`.
+
+`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_10b_audit_due_follows_code_status_and_cadence` — `audit_marked.code_status` equals `code_status`, and `audit_due` follows it.
```
