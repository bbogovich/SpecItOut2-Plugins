---
id: R-VAULT-007.CR-3
target: R-VAULT-007
kind: correction
version: 0.11.2
date: 2026-12-28
issue: "#39"
summary: "as built (#39): search --hybrid leaves handoff questions to recency; absent_not_captured reads the query-log database, counts and limits; tests named"
from: a873cbfefe97
to: 38e465147bdd
---

## Clauses

@ C16 edit
~ `search --hybrid` MUST seed as a hybrid `context` does (R-VAULT-014.C1, C10, C11) and return the shape of a `search` answer, with `retrieval.mode` `hybrid`; without vectors it MUST run full text and say so in `retrieval.note`.{+ A handoff question MUST be answered as `search` without `--hybrid` answers it (R-VAULT-010).+}

## Files

```diff
--- a/TC-5.md
+++ b/TC-5.md
@@ -12,3 +12,5 @@
 
-C16, to be written by #39 in `runtime/tests/`: `search --hybrid` returns `retrieval.mode: hybrid` with stub vectors
-and full text without them.
+C16: `runtime/tests/test_vault_capture_checks.py` `HybridSearchTests`, with stub vectors: a note worded differently from the query comes first with
+`retrieval.mode` `hybrid`, in the shape of a `search` answer; the paths are those of a hybrid `context`'s seeds;
+`--limit`, `weak_match` and the hint follow the best similarity; without vectors the answer is the full-text one
+and `retrieval.note` says so; on the command line `--hybrid` takes no value, keeps the scope and is logged.
--- a/prose.md
+++ b/prose.md
@@ -19 +19,8 @@
 Postgres store builds the same query (`4 <-> 2`, no `:*`).
+
+As built (#39). `search --hybrid` is the seed step of `context` without the expansion: the same fusion, guard and
+weak-match rule, up to `--limit` notes (default 12), each with its `similarity` when the vector list holds it. The
+best similarity alone decides `weak_match`, so a near note clears the flag the any-term pass would have set. On the
+170 `search` queries of the 2026-12-21 baseline set, `--hybrid` left top-1 useful at 0.463 (19 of 41) and raised
+recall@3 from 0.663 to 0.768. A scope still decides first: a note without a project stays out of a `--project`
+check, hybrid or not.
```
