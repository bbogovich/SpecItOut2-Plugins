---
id: R-VAULT-014
title: Hybrid seeds and the weak-match signal
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 14
source: [F-VAULT-4]
constrained_by: [A-VAULT-3, A-VAULT-5]
requires: [R-VAULT-007, R-VAULT-013]
reverse_engineered: true
hash: 46a35300205b
pins: [specification@0.7.1]
---

C1: When vectors are available, `context` MUST seed from the reciprocal rank fusion (k = 60) of the full-text list (its top 50 candidates) and the vector list: notes ranked by their best chunk's cosine similarity among the top 300 chunk hits within the scope and filters, at or above the vector floor.
C2: Each match MUST carry its `similarity` and, when its best chunk has a heading, that heading as `section`; its `score` MUST be the fused score × 100.
C3: `--retrieval text|vector|hybrid` (default `hybrid`) MUST choose full text only, vectors only or both; `retrieval.mode` and `retrieval.note` MUST say which ran and how, and `retrieval.best_similarity` the top similarity.
C4: By default (`weakMatch` combined) `retrieval.weak_match` MUST be set when the best similarity is below the weak-match level and no full-text match covers every term; `VG_WEAK=similarity` (or `weakMatch: "similarity"`) MUST judge by the similarity alone.
C5: `search` MUST add a `retrieval` block and, when its answer came from the any-term pass and vectors are available, set `weak_match` when the best chunk similarity is below the weak-match level.
C6: The vector floor and weak-match level MUST be the measured levels of the index's model (snowflake-arctic-embed-m-v1.5 0.245 and 0.367, or 0.256 and 0.397 when the index holds enrichment-key chunks; bge-small-en-v1.5 and unmeasured models 0.60 and 0.70), replaced in turn by a calibration stored in the index for the model it holds (`vector_thresholds`), by `embedder.vectorFloor` / `embedder.weakAt`, and by `VG_VECTOR_FLOOR` / `VG_WEAK_AT`.
C7: The query MUST be prefixed, before it is embedded, with the model's query instruction (for snowflake-arctic-embed-m-v1.5 `Represent this sentence for searching relevant passages: `), unless `VG_QUERY_PREFIX` or `embedder.queryPrefix` sets another.
C8: `VG_FUSION=weighted` (or `fusion: "weighted"`) MUST weight each list's entries by their own confidence instead of plain rank fusion.
C9: With `VG_RERANK=1` or `reranker.enabled` and the cross-encoder installed, the top 20 fused candidates of a natural-language question (six or more words, a question word first, or a trailing `?`) MUST be re-ordered by the cross-encoder over each note's title and best section; otherwise no reranker MUST run.
<!-- file: TC-1.md -->
---
id: TC-1
title: Fused seeds with sections
verifies: [C1, C2]
---

`runtime/tests/test_vectors.py` `TestWithEmbedder.test_r_vault_045_paraphrase_found_with_section`.
<!-- file: TC-2.md -->
---
id: TC-2
title: Retrieval modes and labels
verifies: [C3, C5]
---

`runtime/tests/test_vault_assessment_2026_11_18.py` `HybridLabelTests.test_label_names_the_ranking`;
`runtime/tests/test_vault_assessment_2026_11_25.py` `ScopeTests.test_search_reports_a_retrieval_block`.
<!-- file: TC-3.md -->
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
<!-- file: TC-4.md -->
---
id: TC-4
title: Weighted fusion and the reranker
verifies: [C8, C9]
---

`runtime/tests/test_vault_retrieval_signals.py` `RerankRoutingTests.test_question_routing`,
`test_passage_is_the_section_with_the_query_terms` and `test_reranker_is_off_by_default`. C8: with
`VG_FUSION=weighted`, a full-text hit covering one of three terms ranks below one covering all three at the
same rank position (No automated test yet.).
<!-- file: prose.md -->
A vector hit below the floor is no evidence: without it every question would seed from the nearest note
however unrelated. Similarities mean different things under different models, so every level is per model
and an index can carry its own calibration (`runtime/eval/calibrate_thresholds.py --write`).

Migrated from R-VAULT-045 of the earlier specification (SRC-17), with F-KNOW-26's calibrated weak-match
signal of the earlier definition (SRC-18).
