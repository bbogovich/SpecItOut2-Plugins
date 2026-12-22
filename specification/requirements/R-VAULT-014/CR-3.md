---
id: R-VAULT-014.CR-3
target: R-VAULT-014
kind: correction
version: 0.10.8
date: 2026-12-21
issue: "#38"
summary: "as built (#38): weak_match by the best similarity alone, an all-terms match included (R-VAULT-014.C4), VG_WEAK removed; calibrate_thresholds.py --baseline (C12, level 0.365 measured, default kept at 0.397 pending the developer); policies name sio-vault vectors status instead of a level (R-VAULT-002.C13)"
from: a756de5b97bd
to: b0850481e59f
---

## Clauses

@ C4 edit
~ [-By default (`weakMatch` combined) -]`retrieval.weak_match` MUST be set when the best similarity is below the weak-match level, also when a full-text match covers every [-term; `VG_WEAK=similarity` (or `weakMatch: "similarity"`) MUST judge by the similarity alone.-]{+term.+}

## Files

```diff
--- a/TC-5.md
+++ b/TC-5.md
@@ -10,3 +10,5 @@
 `test_c11_strong_vector_only_ranks_ahead_of_weak_any_term_hits` and `test_vector_mode_is_unchanged`), with
-stub vectors at floor 0.245 and weak 0.397. C4 and C12 are to be written by #38: an all-terms answer whose
-best similarity is below the level sets `weak_match`; C12 is checked by the replay report on #38.
+stub vectors at floor 0.245 and weak 0.397. C4: `runtime/tests/test_vault_weak_match.py` `WeakAllTermsTests`
+(`test_c4_all_terms_match_below_the_level_is_weak`, `test_c4_all_terms_match_at_or_above_the_level_is_not_weak`).
+C12: `ChooseLevelTests` (`test_level_maximises_youden_j_absent_positive`, `test_lowest_level_on_a_tie`) for
+the chooser of `calibrate_thresholds.py --baseline`; the level itself by the replay report on #38.
--- a/prose.md
+++ b/prose.md
@@ -7,3 +7,3 @@
 
-Rank fusion treats every list's ranks alike, so after a strong full-text match it filled ranks 2–3 with vector neighbours at 0.29–0.35 that nothing supported (VP-8, VP-39: "Psion Series 3a", "QNX Photon", "OS/2 Warp 4"). An all-terms match was never flagged weak, however low its similarity (VP-3). The weak-match level is per model: 0.397 for snowflake-arctic-embed-m-v1.5 with enrichment keys, not the 0.7 earlier texts gave, which was bge-small's.
+Rank fusion treats every list's ranks alike, so after a strong full-text match it filled ranks 2–3 with vector neighbours at 0.29–0.35 that nothing supported (VP-8, VP-39: "Psion Series 3a", "QNX Photon", "OS/2 Warp 4"). An all-terms match was never flagged weak, however low its similarity (VP-3). The weak-match level is per model; `sio-vault vectors status` shows the one in effect and where it came from.
 
@@ -16 +16,15 @@
 ranks 2–3 no longer hold vector-only notes at 0.30–0.35.
+
+Since #38 the best similarity alone decides `weak_match` in hybrid `context`, an all-terms full-text match
+included; the earlier rule that an all-terms match was never weak (`VG_WEAK`, `weakMatch: combined`) is gone,
+and with it the switch. A full-text answer that covers no more than one term of a several-term query is still
+flagged by R-VAULT-007.C9.
+
+Calibration on the 2026-12-21 baseline set (`calibrate_thresholds.py --baseline`, 140 `absent` and 59 `useful`
+queries, absent positive, the level with the highest Youden's J): **0.365**, precision 1.000 and recall 0.043
+(6 of 140 absent queries flagged, no useful one). At the level in effect, 0.397 with enrichment keys, the same
+set gives precision 0.818 and recall 0.064 (9 absent, 2 useful). On this set the best similarity barely
+separates the labels (median 0.612 for absent queries, 0.553 for useful ones): no level raises recall without
+precision falling below the share of absent queries (0.70). A replay at 0.365 keeps top-1 useful at 0.407 but
+lowers recall@3 (0.630 → 0.613) and the replayed weak-flag recall (0.036 → 0.021), so the default was not
+changed in #38; the question went to the developer on #38.
```
