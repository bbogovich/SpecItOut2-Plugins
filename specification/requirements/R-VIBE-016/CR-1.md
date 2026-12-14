---
id: R-VIBE-016.CR-1
target: R-VIBE-016
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: d58bb462ec94
to: c1297eab15db
---

## Clauses

@ meta.source
- [F-VIBE-6]
+ [F-VIBE-6, SRC-21]
@ C4 edit
~ With `--mark-audit`, `vio health` MUST write `last_audit` (`at`, `head` the main HEAD, [-`status`)-]{+`status`, `code_status`)+} into the run state and report it in `audit_marked`.
@ C5 edit
~ The result MUST carry `project`, `since_audit`, `since_refactor`, `issues_committed`, `churn_hot`, `large_files`, `duplicate_blocks`, `duplicate_examples` (at most five), `todo`, `tests` (`files`, `source_files`, `ratio`), `suspects`, `unstable_items`, `untested_requirements`, `uncited_files`, {+`code_status` (the status from the code signals of R-VIBE-014 alone), `audit_due`, +}`status` and `advice`.

## Files

```diff
--- /dev/null
+++ b/TC-4.md
@@ -0,0 +1,7 @@
+---
+id: TC-4
+title: Code status and audit mark
+verifies: [C4, C5]
+---
+
+The result carries `code_status` and `audit_due`; one suspect with clean code gives `status` amber and `code_status` green; `--mark-audit` records `code_status`.
```
