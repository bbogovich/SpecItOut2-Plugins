---
id: R-VAULT-006
title: Keyword and project scopes narrow; they never boost
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 6
source: [F-VAULT-3, F-VAULT-7]
constrained_by: [A-VAULT-3]
reverse_engineered: true
hash: 76cc845d53d0
pins: [specification@0.7.1]
---

C1: `--keyword K[,K]` (repeatable; all ANDed) MUST restrict the results of `search`, `context`, `neighborhood` and `route` to notes carrying every given keyword, applied inside the full-text query and to the vector list before fusion.
C2: The keyword restriction MUST also apply to graph expansion, unless `--keyword-expand off` limits it to the matches.
C3: A keyword MUST NOT change a note's score.
C4: A `--keyword`, `--from-keyword`, `--to-keyword` or `--via-keyword` value that no indexed note carries MUST be the error `{"error": "unknown keyword '<k>'", "nearest": […]}` with exit 2, `nearest` holding up to five carried keywords (containing or contained in it first, then by string similarity, then by note count); "carried" is decided against the index, not against `KEYWORDS.md`.
C5: When the unknown keyword is a project id, the error MUST add the hint `'<k>' is a project id: scope with --project <k> instead of --keyword.`
C6: A carried keyword whose scope matches nothing MUST return an empty result whose hint names `vg keywords`.
C7: `--project a,b` MUST keep the seeds (search matches and the vector list) to notes in any of the named projects, resolving an inventory alias or name to its id, and MUST NOT restrict graph expansion.
C8: A project id that no note carries and the inventory does not define MUST be the error `unknown project '<id>'` with `nearest` ids and exit 2; an inventory project that no note carries MUST return an empty result with a hint saying it has no notes yet.
C9: A query refused for an unknown keyword or project MUST still be logged, with zero results, in the query log and the event log.
<!-- file: TC-1.md -->
---
id: TC-1
title: Keyword scope in matches and expansion
verifies: [C1, C2, C3]
---

`runtime/tests/test_vault_retrieval.py` `RetrievalTest.test_a_keyword_excludes_notes_that_lack_it` and
`test_the_keyword_also_scopes_graph_expansion`; `runtime/tests/test_vault_scope.py`
`TuningTests.test_keyword_scopes_inside_fts_and_expansion`. C3: the same query with and without a keyword
every match carries returns the same scores (No automated test yet. for that comparison).
<!-- file: TC-2.md -->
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
<!-- file: TC-3.md -->
---
id: TC-3
title: Project scope
verifies: [C7, C8]
---

`runtime/tests/test_vault_projects.py` `ProjectTests.test_search_project_scope_is_any_of_and_case_insensitive`,
`test_context_project_scope_limits_seeds` and `test_unknown_project_is_an_error`;
`runtime/tests/test_vault_assessment_2026_11_25.py` `ScopeTests.test_inventory_project_without_notes_is_an_empty_answer`
and `test_alias_scopes_as_its_project`.
<!-- file: prose.md -->
Keywords are a narrower vocabulary than tags, chosen to scope a query, so they filter before ranking rather
than boost. A scoped miss is as likely a wrong scope as a vault gap, so an unknown scope is an error that
names the nearest ones, and it is still logged for curation.

Migrated from R-VAULT-006 of the earlier specification (SRC-17); the project scope is new.
