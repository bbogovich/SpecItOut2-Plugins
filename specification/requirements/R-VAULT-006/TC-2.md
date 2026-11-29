---
id: TC-2
title: Unknown and empty keyword scopes
verifies: [C4, C5, C6, C9]
---

`runtime/tests/test_vault_keywords.py` `UnknownKeywordTests.test_context_unknown_keyword_is_an_error`,
`test_search_unknown_keyword_is_an_error`, `test_neighborhood_unknown_keyword_is_an_error`,
`test_route_end_and_via_keywords_are_checked`, `test_known_keyword_with_no_match_hints_at_keywords`,
`test_unknown_keyword_still_writes_a_query_event` and `test_only_the_unknown_keyword_refusal_is_logged_among_errors`;
`runtime/tests/test_vault_projects.py` `ProjectTests.test_project_id_used_as_keyword_suggests_project`.
