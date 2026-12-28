---
id: TC-5
title: Titles first, length, prefixes and hybrid search
verifies: [C13, C14, C15, C16]
---

`runtime/tests/test_vault_fulltext_ranking.py`: `TitleFirstTests.test_title_match_ranks_ahead_of_a_short_body_match`
and `test_heading_match_ranks_ahead_of_a_body_match_other_factors_equal` (C13);
`LengthTests.test_the_shorter_body_match_ranks_first` (C14);
`WholeTokenTests.test_a_dotted_number_matches_only_its_sequence`, `test_a_short_capitalised_term_is_not_a_prefix`
and `test_a_lower_case_or_long_term_is_still_a_prefix` (C15).

C16: `runtime/tests/test_vault_capture_checks.py` `HybridSearchTests`, with stub vectors: a note worded differently from the query comes first with
`retrieval.mode` `hybrid`, in the shape of a `search` answer; the paths are those of a hybrid `context`'s seeds;
`--limit`, `weak_match` and the hint follow the best similarity; without vectors the answer is the full-text one
and `retrieval.note` says so; on the command line `--hybrid` takes no value, keeps the scope and is logged.
