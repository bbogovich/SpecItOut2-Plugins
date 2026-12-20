---
id: R-VAULT-014.CR-1
target: R-VAULT-014
kind: revision
version: 0.10.0
date: 2026-12-20
issue: "#34"
summary: "#34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42)"
from: 46a35300205b
to: ca1f2acf00d3
---

## Clauses

@ C4 edit
~ By default (`weakMatch` combined) `retrieval.weak_match` MUST be set when the best similarity is below the weak-match [-level-]{+level,+} [-and-]{+also+} [-no-]{+when a+} full-text match covers every term; `VG_WEAK=similarity` (or `weakMatch: "similarity"`) MUST judge by the similarity alone.
@ C10 insert after C9
+ When the full-text list holds a match covering every term, the hybrid seeds MUST NOT include a vector-only candidate (one without a full-text match) whose similarity is below the weak-match level.
@ C11 insert after C10
+ A vector-only candidate at or above the weak-match level MUST be kept, and when no full-text match covers every term it MUST rank ahead of full-text candidates whose similarity is below the weak-match level.
@ C12 insert after C11
+ The default weak-match level of snowflake-arctic-embed-m-v1.5 MUST be the level that `calibrate_thresholds.py` chooses on the baseline set (R-VAULT-030.C7), with `absent` as the positive label, and the level and its precision and recall MUST be recorded in the requirement's prose.

## Files

```diff
--- /dev/null
+++ b/TC-5.md
@@ -0,0 +1,7 @@
+---
+id: TC-5
+title: Fusion beside an all-terms match; weak all-terms matches
+verifies: [C4, C10, C11, C12]
+---
+
+To be written by #35 and #38 in `runtime/tests/`: with stub vectors, an all-terms full-text hit and a vector-only note at 0.30 seed only the hit; a vector-only note at 0.50 beside a any-term hit at 0.30 ranks first; an all-terms answer whose best similarity is below the level sets `weak_match`. C12 is checked by the replay report on #38.
--- a/prose.md
+++ b/prose.md
@@ -6 +6,3 @@
 signal of the earlier definition (SRC-18).
+
+Rank fusion treats every list's ranks alike, so after a strong full-text match it filled ranks 2–3 with vector neighbours at 0.29–0.35 that nothing supported (VP-8, VP-39: "Psion Series 3a", "QNX Photon", "OS/2 Warp 4"). An all-terms match was never flagged weak, however low its similarity (VP-3). The weak-match level is per model: 0.397 for snowflake-arctic-embed-m-v1.5 with enrichment keys, not the 0.7 earlier texts gave, which was bge-small's.
```
