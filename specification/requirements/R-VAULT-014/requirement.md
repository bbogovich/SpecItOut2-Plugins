---
id: R-VAULT-014
title: Hybrid seeds and the weak-match signal
status: active
version: 0.10.5
rev: 2
page: VAULT.1
slot: reqs
order: 14
source: [F-VAULT-4]
constrained_by: [A-VAULT-3, A-VAULT-5]
requires: [R-VAULT-007, R-VAULT-013]
reverse_engineered: true
hash: a756de5b97bd
pins: [specification@0.7.1]
refs: [R-VAULT-030]
---

C1: When vectors are available, `context` MUST seed from the reciprocal rank fusion (k = 60) of the full-text list (its top 50 candidates) and the vector list: notes ranked by their best chunk's cosine similarity among the top 300 chunk hits within the scope and filters, at or above the vector floor.
C2: Each match MUST carry its `similarity` and, when its best chunk has a heading, that heading as `section`; its `score` MUST be the fused score × 100.
C3: `--retrieval text|vector|hybrid` (default `hybrid`) MUST choose full text only, vectors only or both; `retrieval.mode` and `retrieval.note` MUST say which ran and how, and `retrieval.best_similarity` the top similarity.
C4: By default (`weakMatch` combined) `retrieval.weak_match` MUST be set when the best similarity is below the weak-match level, also when a full-text match covers every term; `VG_WEAK=similarity` (or `weakMatch: "similarity"`) MUST judge by the similarity alone.
C5: `search` MUST add a `retrieval` block and, when its answer came from the any-term pass and vectors are available, set `weak_match` when the best chunk similarity is below the weak-match level.
C6: The vector floor and weak-match level MUST be the measured levels of the index's model (snowflake-arctic-embed-m-v1.5 0.245 and 0.367, or 0.256 and 0.397 when the index holds enrichment-key chunks; bge-small-en-v1.5 and unmeasured models 0.60 and 0.70), replaced in turn by a calibration stored in the index for the model it holds (`vector_thresholds`), by `embedder.vectorFloor` / `embedder.weakAt`, and by `VG_VECTOR_FLOOR` / `VG_WEAK_AT`.
C7: The query MUST be prefixed, before it is embedded, with the model's query instruction (for snowflake-arctic-embed-m-v1.5 `Represent this sentence for searching relevant passages: `), unless `VG_QUERY_PREFIX` or `embedder.queryPrefix` sets another.
C8: `VG_FUSION=weighted` (or `fusion: "weighted"`) MUST weight each list's entries by their own confidence instead of plain rank fusion.
C9: With `VG_RERANK=1` or `reranker.enabled` and the cross-encoder installed, the top 20 fused candidates of a natural-language question (six or more words, a question word first, or a trailing `?`) MUST be re-ordered by the cross-encoder over each note's title and best section; otherwise no reranker MUST run.
C10: When the full-text list holds a match covering every term, the hybrid seeds MUST NOT include a vector-only candidate (one without a full-text match and not named by the query's entity links) whose similarity is below the weak-match level.
C11: A vector-only candidate at or above the weak-match level MUST be kept, and when no full-text match covers every term, every candidate at or above the weak-match level MUST rank ahead of the candidates below it, rank fusion ordering each group.
C12: The default weak-match level of snowflake-arctic-embed-m-v1.5 MUST be the level that `calibrate_thresholds.py` chooses on the baseline set (R-VAULT-030.C7), with `absent` as the positive label, and the level and its precision and recall MUST be recorded in the requirement's prose.
