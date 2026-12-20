---
id: R-VAULT-026.CR-1
target: R-VAULT-026
kind: revision
version: 0.10.0
date: 2026-12-20
issue: "#34"
summary: "#34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42)"
from: 0f01ec6482f4
to: 5c55d5372b6d
---

## Clauses

@ C9 insert after C8
+ `doctor` MUST list `unchained_series`: notes of the same type whose titles differ only in a date or a number and that no `supersedes` or `extends` link joins to the next.

## Files

```diff
--- /dev/null
+++ b/TC-4.md
@@ -0,0 +1,7 @@
+---
+id: TC-4
+title: Unchained series
+verifies: [C9]
+---
+
+To be written by #43 in `runtime/tests/`: two fixture notes `Retrieval evaluation 2026-11-26` and `Retrieval evaluation 2026-12-14` are listed until one `supersedes` the other.
```
