---
id: R-VAULT-010.CR-2
target: R-VAULT-010
kind: correction
version: 0.10.7
date: 2026-12-21
issue: "#37"
summary: "as built (#37): latest-result tie-break in search and hybrid context, within a fusion tier; embedded text without symbol tokens, formula-dense chunks behind heading and summary, hash over the embedded text with a rule version; TC-4 and TC-6 name their tests"
from: 6bd5b5c29286
to: 7404e414d307
---

## Clauses

@ C7 replace
- A query asking for the latest result (`latest`, `newest`, `most recent`, `current`) MUST break near-ties (scores within 10% of each other) between notes of the same type by their `updated` date, newest first, and MUST say so in `recency`.
+ A query asking for the latest result (`latest`, `newest`, `most recent`, `current`) MUST, in `search` and in a hybrid `context`, break near-ties between notes of the same type by their `updated` date, newest first, and MUST say so in `recency`: walking down the ranking, notes scoring within 10% of the first of a run (in `context`, of the fused score, within one fusion tier and before the seeds are cut) are a near-tie, and the places notes of one type hold in it are refilled with them newest first.

## Files

```diff
--- a/TC-4.md
+++ b/TC-4.md
@@ -6,2 +6,2 @@
 
-To be written by #37 and #40 in `runtime/tests/`: two evaluation notes of equal score, dated a month apart, return the newer first for "latest retrieval evaluation" and in path order otherwise; a handoff query with `--project p` lists a daily log naming `p` and leaves out one that does not.
+C7: `runtime/tests/test_vault_latest_and_embedded_text.py` `LatestResultTests.test_latest_question_puts_the_newer_note_first`, `test_other_questions_keep_the_score_order` (two evaluation notes a month apart, the older scoring a little higher within the band: the newer first for "latest retrieval evaluation" in `search` and `context`, the score order otherwise) and `test_only_near_ties_of_one_type_move`. C8: to be written by #40: a handoff query with `--project p` lists a daily log naming `p` and leaves out one that does not.
--- a/prose.md
+++ b/prose.md
@@ -5 +5,3 @@
 "What did the latest measurement show?" returned older evaluation notes first (VP-28), and project handoffs listed daily logs that never mention the project (VP-35).
+
+The tie-break is deliberately narrow: it moves a newer note only past notes of its own type that score within 10% of it, so a latest-result question still returns the best answer when one stands out. With the reranker on, the reranker's order stands.
```
