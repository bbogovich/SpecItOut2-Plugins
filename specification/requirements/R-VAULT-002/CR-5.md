---
id: R-VAULT-002.CR-5
target: R-VAULT-002
kind: correction
version: 0.10.8
date: 2026-12-21
issue: "#38"
summary: "as built (#38): weak_match by the best similarity alone, an all-terms match included (R-VAULT-014.C4), VG_WEAK removed; calibrate_thresholds.py --baseline (C12, level 0.365 measured, default kept at 0.397 pending the developer); policies name sio-vault vectors status instead of a level (R-VAULT-002.C13)"
from: 2e188d86501c
to: 1e80e212b2cb
---

## Clauses

(none)

## Files

```diff
--- a/TC-5.md
+++ b/TC-5.md
@@ -6,2 +6,5 @@
 
-To be written by #38 and #39 in `runtime/tests/`: the shipped `vault-retrieval` and `vault-capture` policies contain no `0.7` or other weak-match figure and name `vectors status`; the capture policy's check command includes `--hybrid`.
+C13: `runtime/tests/test_vault_weak_match.py` `PolicyLevelTests.test_policies_state_no_level_and_name_vectors_status`:
+the shipped `vault-retrieval` and `vault-capture` policies state no figure on a line about weak matches and
+name `sio-vault vectors status`. C14 is to be written by #39: the capture policy's check command includes
+`--hybrid`.
```
