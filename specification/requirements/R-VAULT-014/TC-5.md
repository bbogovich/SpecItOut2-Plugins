---
id: TC-5
title: Fusion beside an all-terms match; weak all-terms matches
verifies: [C4, C10, C11, C12]
---

C10, C11: `runtime/tests/test_vault_hybrid_fusion.py` `HybridFusionTests`
(`test_c10_weak_vector_only_dropped_beside_an_all_terms_match`,
`test_c11_strong_vector_only_kept_beside_an_all_terms_match`,
`test_c11_strong_vector_only_ranks_ahead_of_weak_any_term_hits` and `test_vector_mode_is_unchanged`), with
stub vectors at floor 0.245 and weak 0.397. C4: `runtime/tests/test_vault_weak_match.py` `WeakAllTermsTests`
(`test_c4_all_terms_match_below_the_level_is_weak`, `test_c4_all_terms_match_at_or_above_the_level_is_not_weak`).
C12: `ChooseLevelTests` (`test_level_maximises_youden_j_absent_positive`, `test_lowest_level_on_a_tie`) for
the chooser of `calibrate_thresholds.py --baseline`; the level itself by the replay report on #38.
