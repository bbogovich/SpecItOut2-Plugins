---
id: TC-3
title: Weak match and thresholds
verifies: [C4, C6, C7]
---

`runtime/tests/test_vectors.py` `TestWithEmbedder.test_weak_match_follows_the_index_calibration`,
`TestThresholds.test_defaults_without_a_calibration`, `test_index_calibration_for_the_model_it_holds`,
`test_calibration_for_another_model_is_ignored`, `test_malformed_calibration_is_ignored` and
`test_config_then_environment_override_the_index`; `runtime/tests/test_vault_enrich.py`
`TestModelProfiles.test_arctic_levels_with_and_without_key_chunks`, `test_bge_small_keeps_its_levels` and
`test_query_prefix_follows_the_model`.
