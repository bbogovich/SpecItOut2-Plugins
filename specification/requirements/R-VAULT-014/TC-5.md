---
id: TC-5
title: Fusion beside an all-terms match; weak all-terms matches
verifies: [C4, C10, C11, C12]
---

C10, C11: `runtime/tests/test_vault_hybrid_fusion.py` `HybridFusionTests`
(`test_c10_weak_vector_only_dropped_beside_an_all_terms_match`,
`test_c11_strong_vector_only_kept_beside_an_all_terms_match`,
`test_c11_strong_vector_only_ranks_ahead_of_weak_any_term_hits` and `test_vector_mode_is_unchanged`), with
stub vectors at floor 0.245 and weak 0.397. C4 and C12 are to be written by #38: an all-terms answer whose
best similarity is below the level sets `weak_match`; C12 is checked by the replay report on #38.
