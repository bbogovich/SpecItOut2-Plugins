---
id: R-VAULT-014.CR-2
target: R-VAULT-014
kind: correction
version: 0.10.5
date: 2026-12-21
issue: "#35"
summary: "as built (#35): vector-only seeds below the weak level dropped beside an all-terms match (entity-named notes excepted); strong candidates first when none covers every term; TC-5 names the tests"
from: ca1f2acf00d3
to: a756de5b97bd
---

## Clauses

@ C10 edit
~ When the full-text list holds a match covering every term, the hybrid seeds MUST NOT include a vector-only candidate (one without a full-text [-match)-]{+match and not named by the query's entity links)+} whose similarity is below the weak-match level.
@ C11 edit
~ A vector-only candidate at or above the weak-match level MUST be kept, and when no full-text match covers every [-term-]{+term,+} [-it-]{+every candidate at or above the weak-match level+} MUST rank ahead of [-full-text-]{+the+} candidates [-whose similarity is -]below [-the-]{+it,+} [-weak-match-]{+rank+} [-level.-]{+fusion ordering each group.+}

## Files

```diff
--- a/TC-5.md
+++ b/TC-5.md
@@ -6,2 +6,7 @@
 
-To be written by #35 and #38 in `runtime/tests/`: with stub vectors, an all-terms full-text hit and a vector-only note at 0.30 seed only the hit; a vector-only note at 0.50 beside a any-term hit at 0.30 ranks first; an all-terms answer whose best similarity is below the level sets `weak_match`. C12 is checked by the replay report on #38.
+C10, C11: `runtime/tests/test_vault_hybrid_fusion.py` `HybridFusionTests`
+(`test_c10_weak_vector_only_dropped_beside_an_all_terms_match`,
+`test_c11_strong_vector_only_kept_beside_an_all_terms_match`,
+`test_c11_strong_vector_only_ranks_ahead_of_weak_any_term_hits` and `test_vector_mode_is_unchanged`), with
+stub vectors at floor 0.245 and weak 0.397. C4 and C12 are to be written by #38: an all-terms answer whose
+best similarity is below the level sets `weak_match`; C12 is checked by the replay report on #38.
--- a/prose.md
+++ b/prose.md
@@ -8 +8,9 @@
 Rank fusion treats every list's ranks alike, so after a strong full-text match it filled ranks 2–3 with vector neighbours at 0.29–0.35 that nothing supported (VP-8, VP-39: "Psion Series 3a", "QNX Photon", "OS/2 Warp 4"). An all-terms match was never flagged weak, however low its similarity (VP-3). The weak-match level is per model: 0.397 for snowflake-arctic-embed-m-v1.5 with enrichment keys, not the 0.7 earlier texts gave, which was bge-small's.
+
+Since #35 a vector-only candidate below the weak-match level leaves the fusion when full text found a note
+covering every term, and when none did, every candidate at or above the level ranks ahead of the rest, so a
+strong match by meaning is not buried under one-word full-text hits. Notes the query names by title (entity
+links, opt-in) are not vector-only. Pure vector retrieval (`--retrieval vector`) is unchanged. Replay of the
+2026-12-21 baseline set (R-VAULT-030.C9), against the replay before the change: top-1 useful 0.339 → 0.339
+(20 of 59), recall@3 0.605 → 0.621; on "Psion Series 3a", "QNX Photon" and "OS/2 Warp 4 Workplace Shell"
+ranks 2–3 no longer hold vector-only notes at 0.30–0.35.
```
