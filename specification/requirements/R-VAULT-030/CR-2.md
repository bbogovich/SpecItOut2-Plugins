---
id: R-VAULT-030.CR-2
target: R-VAULT-030
kind: correction
version: 0.10.4
date: 2026-12-21
issue: "#34"
summary: "as built (#34): baseline set and replay options, defaults and figures; project scope as a list; compare-actor and project-scope tests named; A-VAULT-6 provides the replay"
from: 4f7e60cee6f3
to: 2e8a453ae50b
---

## Clauses

@ C7 replace
- `runtime/eval/make_baseline.py [--days N] [--out FILE]` MUST freeze from the query log a labelled set: each query whose feedback names a useful note (label `useful`, with those notes) or reports it `--absent` (label `absent`), leaving out test and compare actors, with its text, command and options, written to `<evalDir>/baseline-<date>.jsonl`; it MUST NOT overwrite an existing file.
+ `runtime/eval/make_baseline.py [--days N] [--out FILE] [--eval-dir DIR]` MUST freeze from the query log (`VG_LOG_DB`, else `logDb`) a labelled set: each query of the last N days (default 7) whose latest feedback names a useful note (label `useful`, with those notes) or reports it `--absent` (label `absent`), leaving out test and compare actors and queries that ended in an error, with its query id, text, command, recorded options and recorded top result and weak flag, written to `<eval-dir>/baseline-<date>.jsonl` (default `~/.specitout/eval`); it MUST NOT overwrite an existing file, and MUST exit 2 instead.
@ C8 replace
- `runtime/eval/run_eval.py replay <set> [--out FILE] [--compare EARLIER]` MUST re-run each query of a set with its recorded command and options, as actor `agent:compare` and with `VG_LOG_ENABLED=0`, and MUST report top-1 useful and recall@3 over the `useful` queries, the weak flag's precision and recall with `absent` as the positive label, and one row per query; `--compare` MUST report each figure's change against an earlier report.
+ `runtime/eval/run_eval.py replay <set> [--out FILE] [--compare EARLIER] [--pkg ROOT] [--config C] [--vault V] [--db DB]` MUST re-run each query of a set through the CLI of the package at `ROOT` (default this checkout) with its recorded command and options, as actor `agent:compare` and with `VG_LOG_ENABLED=0`, and MUST report top-1 useful (the share of `useful` queries whose first returned note was reported useful) and recall@3 (the mean share of a `useful` query's useful notes among its first three returned notes), the weak flag's precision and recall with `absent` as the positive label, and one row per query, written to `--out` (default `replay-<set>-<time>.json` beside the set); `--compare` MUST report each figure's change against an earlier report and the queries whose top-1, recall@3 or weak flag changed.

## Files

```diff
--- a/TC-3.md
+++ b/TC-3.md
@@ -6,2 +6,6 @@
 
-To be written by #34 in `runtime/tests/`: on a fixture query log with two useful, one absent and one `agent:compare` query, `make_baseline.py` writes three labelled rows and refuses to overwrite; `replay` on a fixture vault reports top-1 useful, recall@3 and weak precision and recall, and two replays of an unchanged index give identical figures. C9 is checked on each ranking issue (#35–#38) by the replay reports on the issue.
+`runtime/tests/test_vault_baseline.py` `BaselineAndReplayTests.test_baseline_labels_rows_and_refuses_to_overwrite`
+(two useful, one absent and one `agent:compare` query give three labelled rows; a second run exits 2 and leaves the
+file unchanged) and `test_replay_reports_the_figures_and_is_repeatable` (top-1 useful, recall@3 and weak precision
+and recall reported, nothing logged, and a second replay with `--compare` gives identical figures and zero changes).
+C9 is checked on each ranking issue (#35–#38) by the replay reports on the issue.
--- a/prose.md
+++ b/prose.md
@@ -9 +9,3 @@
 The generated question set (C5) measures retrieval on questions a model wrote. The baseline set (C7) measures it on questions agents actually asked, labelled by their own feedback, so a ranking change is judged by the queries it would have helped or hurt. The replay runs as `agent:compare`, which curation leaves out (R-VAULT-025.C8), and logs nothing.
+
+As built (#34), a set's `absent` label records what the vault held when the query ran. A capture often follows such a query, so a replay against today's index finds many of them answered, and the weak flag's recall over them is low by construction; compare replays of one set against each other, never against the figures recorded at query time.
```
