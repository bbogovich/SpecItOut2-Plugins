---
id: R-VAULT-002.CR-6
target: R-VAULT-002
kind: correction
version: 0.11.2
date: 2026-12-28
issue: "#39"
summary: "as built (#39): search --hybrid leaves handoff questions to recency; absent_not_captured reads the query-log database, counts and limits; tests named"
from: 1e80e212b2cb
to: 26f8368765cc
---

## Clauses

(none)

## Files

```diff
--- a/TC-5.md
+++ b/TC-5.md
@@ -8,3 +8,4 @@
 the shipped `vault-retrieval` and `vault-capture` policies state no figure on a line about weak matches and
-name `sio-vault vectors status`. C14 is to be written by #39: the capture policy's check command includes
-`--hybrid`.
+name `sio-vault vectors status`. C14: `runtime/tests/test_vault_capture_checks.py`
+`CapturePolicyTests.test_c14_the_check_step_is_a_hybrid_search`: the shipped `vault-capture` policy's check step is
+`sio-vault search "<key phrase>" --hybrid --keyword <scope> --limit 5`.
```
