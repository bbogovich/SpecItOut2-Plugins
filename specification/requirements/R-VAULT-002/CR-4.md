---
id: R-VAULT-002.CR-4
target: R-VAULT-002
kind: revision
version: 0.10.0
date: 2026-12-20
issue: "#34"
summary: "#34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42)"
from: cceb74f79a95
to: 2e188d86501c
---

## Clauses

@ C13 insert after C12
+ The policies MUST NOT state a numeric weak-match level; they MUST name `sio-vault vectors status` as where the level in effect is shown.
@ C14 insert after C13
+ The capture policy's check step MUST run `sio-vault search "<key phrase>" --hybrid --keyword <scope> --limit 5`.

## Files

```diff
--- /dev/null
+++ b/TC-5.md
@@ -0,0 +1,7 @@
+---
+id: TC-5
+title: Policy text on weak matches and capture checks
+verifies: [C13, C14]
+---
+
+To be written by #38 and #39 in `runtime/tests/`: the shipped `vault-retrieval` and `vault-capture` policies contain no `0.7` or other weak-match figure and name `vectors status`; the capture policy's check command includes `--hybrid`.
```
