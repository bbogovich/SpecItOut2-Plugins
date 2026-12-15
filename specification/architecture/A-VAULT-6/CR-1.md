---
id: A-VAULT-6.CR-1
target: A-VAULT-6
kind: correction
version: 0.6.1
date: 2026-12-15
issue: "#22"
summary: "as built (#22): the evaluation scripts' shared helper eval_common.py"
from: dc8fc68c32fc
to: 38a3e25b210b
---

## Clauses

@ P4 insert after P3
+ provides: the evaluation scripts' shared helper `runtime/eval/eval_common.py` (the judge loop, qrels and label files, `dcg`, `fmt`, `boot`, report output) for `stage_eval.py` and `project_eval.py`, which keep their workers, prompts, `per_query` and metric lists; development only, not shipped

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -4 +4,3 @@
 database and the ledger.
+
+The evaluation harness (R-VAULT-030) lives in `runtime/eval/`, outside the shipped plugins. Its two staged comparison scripts share one helper module; what really differs between them (the worker source, the judge prompts and cards, `per_query`, the metric lists and the report layout) stays in each script.
```
