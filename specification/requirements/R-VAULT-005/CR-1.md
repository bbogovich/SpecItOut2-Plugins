---
id: R-VAULT-005.CR-1
target: R-VAULT-005
kind: revision
version: 0.10.0
date: 2026-12-20
issue: "#34"
summary: "#34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42)"
from: a1c128653fa7
to: b055d2d6384c
---

## Clauses

@ C11 insert after C10
+ The index MUST hold the proposals ledger (one pseudo-note per proposal, path `@proposals/VP-<n>`) and the analysis reports and assessments (`@analysis/<file>`) as read-only notes that `search` and `context` return and mark `readOnly`, and every write command MUST refuse them.

## Files

```diff
--- /dev/null
+++ b/TC-5.md
@@ -0,0 +1,7 @@
+---
+id: TC-5
+title: Ledger and reports as read-only notes
+verifies: [C11]
+---
+
+To be written by #43 in `runtime/tests/`: with a fixture ledger, `search "<a proposal's title>"` returns `@proposals/VP-1` marked `readOnly`, and `meta`, `link` and `capture --supersedes` on it exit 2.
--- a/prose.md
+++ b/prose.md
@@ -5 +5,3 @@
 earlier A-VAULT-2.
+
+Agents asked the vault what had been proposed or measured and found nothing, because the ledger and the assessments lived outside it (VP-30).
```
