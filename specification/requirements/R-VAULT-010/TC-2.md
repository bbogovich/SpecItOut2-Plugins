---
id: TC-2
title: Brief answers
verifies: [C3, C4]
---

`runtime/tests/test_vault_assessment_2026_11_18.py` `BriefContextTests.test_brief_keeps_matches_and_links_but_not_edges`,
`test_brief_drops_a_summary_that_restates_the_title`, `test_config_can_make_brief_the_default` and
`test_brief_and_entity_links_are_switches_anywhere_on_the_line`. C4: after `context --brief`, the query log's
`query_results` for its id include the context nodes (No automated test yet. for that check).
