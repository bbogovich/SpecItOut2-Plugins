---
id: TC-4
title: Term coverage, weak match and options
verifies: [C9, C10, C11, C12]
---

`runtime/tests/test_vault_retrieval_signals.py` `TermCoverageTests.test_results_report_terms_matched`,
`test_single_term_fallback_is_weak` and `test_phrase_first_prefers_the_adjacent_name`; `runtime/tests/test_vectors.py`
`TestCoverage.test_r_vault_008_title_match_outranks_repeated_body_term`, `test_shorter_note_wins_at_equal_coverage`
and `test_stopwords_dropped`. `sio-vault search` with no term exits 2 with `search requires a term` (No automated test yet.
for C12).
