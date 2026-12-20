---
id: R-VAULT-030.CR-1
target: R-VAULT-030
kind: revision
version: 0.10.0
date: 2026-12-20
issue: "#34"
summary: "#34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42)"
from: 35a21c010211
to: 4f7e60cee6f3
---

## Clauses

@ C7 insert after C6
+ `runtime/eval/make_baseline.py [--days N] [--out FILE]` MUST freeze from the query log a labelled set: each query whose feedback names a useful note (label `useful`, with those notes) or reports it `--absent` (label `absent`), leaving out test and compare actors, with its text, command and options, written to `<evalDir>/baseline-<date>.jsonl`; it MUST NOT overwrite an existing file.
@ C8 insert after C7
+ `runtime/eval/run_eval.py replay <set> [--out FILE] [--compare EARLIER]` MUST re-run each query of a set with its recorded command and options, as actor `agent:compare` and with `VG_LOG_ENABLED=0`, and MUST report top-1 useful and recall@3 over the `useful` queries, the weak flag's precision and recall with `absent` as the positive label, and one row per query; `--compare` MUST report each figure's change against an earlier report.
@ C9 insert after C8
+ A change to ranking, fusion or the weak-match signal MUST be adopted only when a replay of the current baseline set shows top-1 useful no lower than before it, both reports recorded on its issue.

## Files

```diff
--- /dev/null
+++ b/TC-3.md
@@ -0,0 +1,7 @@
+---
+id: TC-3
+title: Baseline set and replay
+verifies: [C7, C8, C9]
+---
+
+To be written by #34 in `runtime/tests/`: on a fixture query log with two useful, one absent and one `agent:compare` query, `make_baseline.py` writes three labelled rows and refuses to overwrite; `replay` on a fixture vault reports top-1 useful, recall@3 and weak precision and recall, and two replays of an unchanged index give identical figures. C9 is checked on each ranking issue (#35–#38) by the replay reports on the issue.
--- a/prose.md
+++ b/prose.md
@@ -7 +7,3 @@
 twelve-question set.
+
+The generated question set (C5) measures retrieval on questions a model wrote. The baseline set (C7) measures it on questions agents actually asked, labelled by their own feedback, so a ranking change is judged by the queries it would have helped or hurt. The replay runs as `agent:compare`, which curation leaves out (R-VAULT-025.C8), and logs nothing.
```
