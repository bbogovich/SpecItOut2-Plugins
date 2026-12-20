---
id: R-VAULT-010.CR-1
target: R-VAULT-010
kind: revision
version: 0.10.0
date: 2026-12-20
issue: "#34"
summary: "#34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42)"
from: ba38706e2b92
to: 6bd5b5c29286
---

## Clauses

@ C7 insert after C6
+ A query asking for the latest result (`latest`, `newest`, `most recent`, `current`) MUST break near-ties (scores within 10% of each other) between notes of the same type by their `updated` date, newest first, and MUST say so in `recency`.
@ C8 insert after C7
+ A handoff answer scoped with `--project` MUST list only the daily logs that mention the project's id, name or an alias.

## Files

```diff
--- /dev/null
+++ b/TC-4.md
@@ -0,0 +1,7 @@
+---
+id: TC-4
+title: Latest results and project handoffs
+verifies: [C7, C8]
+---
+
+To be written by #37 and #40 in `runtime/tests/`: two evaluation notes of equal score, dated a month apart, return the newer first for "latest retrieval evaluation" and in path order otherwise; a handoff query with `--project p` lists a daily log naming `p` and leaves out one that does not.
--- a/prose.md
+++ b/prose.md
@@ -3 +3,3 @@
 and drops the edge list, about half the tokens.
+
+"What did the latest measurement show?" returned older evaluation notes first (VP-28), and project handoffs listed daily logs that never mention the project (VP-35).
```
