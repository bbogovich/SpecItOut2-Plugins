---
id: TC-4
title: Weighted fusion and the reranker
verifies: [C8, C9]
---

`runtime/tests/test_vault_retrieval_signals.py` `RerankRoutingTests.test_question_routing`,
`test_passage_is_the_section_with_the_query_terms` and `test_reranker_is_off_by_default`. C8: with
`VG_FUSION=weighted`, a full-text hit covering one of three terms ranks below one covering all three at the
same rank position (No automated test yet.).
