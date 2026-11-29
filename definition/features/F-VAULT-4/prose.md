**Problem.** Full-text ranking finds notes that share the question's words; a question in other words finds
nothing, or only notes sharing one generic word.

**Change.** Vectors join full text as a second seed list, fused by rank, with model-specific thresholds
measured on the evaluation harness. Embedding runs in a separate process so the client itself stays on the
standard library (ADR-VAULT-2).

Migrated from F-KNOW-10 (hybrid seeds with rank fusion, a local reranker only if measured), F-KNOW-15 (questions
and aliases indexed per note) and F-KNOW-26 (calibrated weak-match thresholds) of the earlier definition
(SRC-18). As built, keys are written by a local model rather than by the capturing agent, and PageRank and
usefulness reranking are not built.
