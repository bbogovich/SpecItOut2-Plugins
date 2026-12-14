---
id: R-VAULT-002.CR-1
target: R-VAULT-002
kind: revision
version: 0.4.1
date: 2026-12-14
issue: "#3"
summary: "as built (#3): vault agents declare effort (R-VAULT-002 C11)"
from: 5ebd3745b657
to: 2ad38b0d5c95
---

## Clauses

@ C11 insert after C10
+ The agents `vault-curator`, `vault-librarian` and `vault-scribe` MUST declare the effort `medium`, `low` and `low`.

## Files

```diff
--- a/TC-3.md
+++ b/TC-3.md
@@ -3,3 +3,3 @@
 title: Capture policy, skills and agents
-verifies: [C6, C7, C8, C9, C10]
+verifies: [C6, C7, C8, C9, C10, C11]
 ---
@@ -11,2 +11,2 @@
 "at most 20 notes curated per pass", "Never delete a note", "Never change a note's body", "Never write to a
-read-only area" and "Needs developer decision". Checked by reading the files; No automated test yet.
+read-only area" and "Needs developer decision". Their front matter `effort` is `medium`, `low` and `low` (`tests/test_build.py`). The rest is checked by reading the files; no other automated test yet.
```
