---
id: R-VAULT-025
title: The curation report and the curator
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 25
source: [F-VAULT-8]
constrained_by: [A-VAULT-6, A-VAULT-7]
requires: [R-VAULT-024]
reverse_engineered: true
hash: 22ede4d0cb8d
pins: [specification@0.7.1]
---

C1: `sio-vault curation [--days N] [--limit N]` MUST read the `query` events of the daily logs in the window (default 7 days) and the index, and write nothing.
C2: The report MUST give the query volume and its split by command, the zero-result and any-term query counts, the approximate applicable share, the relation mix of expansions, the `relates-to` links most traversed (`retype_candidates`, per unordered note pair, ranked by distinct queries, at most `--limit`, default 15), notes that brought four or more results into one query without being labelled hubs (`hub_candidates`), the hubs skipped, notes sharing a file name (`same_name_notes`), and the zero-result and any-term queries with their query ids.
C3: Each ranked link, hub candidate and skipped hub MUST cite up to three example queries.
C4: The report MUST leave out the events of queries served by `vg serve` (`arguments.via` `"serve"`) and of actors whose name starts with `test`, unless `--include-serve` or `--include-tests` is given, and MUST report how many it left out.
C5: An unparseable log line MUST be skipped without changing the counts.
C6: The report MUST add `similar_unlinked`: up to 30 note pairs whose similarity lies in the model's similar band (snowflake-arctic-embed-m-v1.5 0.809–0.944, bge-small-en-v1.5 0.90–0.97) and that have no link either way, leaving out daily logs and excluded folders, or `available: false` with the reason when vectors are unavailable.
C7: The `vault-curator` agent MUST offer a curation pass and a read-only effectiveness analysis, MUST take its work from this report, `sio-vault doctor` and `sio-vault stats`, and MUST report contradictions, deletions and mislabelled hubs to the developer instead of resolving them.
<!-- file: TC-1.md -->
---
id: TC-1
title: Report contents and citations
verifies: [C1, C2, C3]
---

`runtime/tests/test_vault_scope.py` `CurationTests.test_report_from_log`; `runtime/tests/test_vault_effectiveness.py`
`EffectivenessTests.test_applicable_share_follows_r_mon_007`, `test_volume_by_command`,
`test_ranked_links_and_hubs_cite_their_queries` and `test_analysis_writes_nothing`;
`runtime/tests/test_vault_assessment_2026_11_25.py` `CurationTests.test_same_name_notes_are_listed`;
`runtime/tests/test_vault_querylog.py` `MatchModeTests.test_curation_reports_any_term_fallbacks_as_gaps`;
`runtime/tests/test_vault_keywords.py` `UnknownKeywordTests.test_curation_tells_scopes_apart`.
<!-- file: TC-2.md -->
---
id: TC-2
title: Exclusions and torn lines
verifies: [C4, C5]
---

`runtime/tests/test_vault_logfields.py` `CurationServeTests.test_serve_replays_are_excluded_by_default`;
`runtime/tests/test_vault_querylog.py` `QueryLogIsolationTests.test_test_actor_is_recorded_but_excluded`;
`runtime/tests/test_vault_scope.py` `CurationTests.test_report_from_log` (a torn line in the fixture log).
<!-- file: TC-3.md -->
---
id: TC-3
title: Similar unlinked pairs and the curator
verifies: [C6, C7]
---

With vectors, two unlinked notes on one subject appear in `similar_unlinked.pairs`, and after
`sio-vault link` between them they do not; `SIO-Vault/agents/vault-curator.md` names `sio-vault curation`,
`doctor` and `stats` in its first pass and has a section "Effectiveness analysis — read-only" and a
"Needs developer decision" list. No automated test yet.
<!-- file: prose.md -->
The static graph cannot say which links mislead real queries; the logs can, because they record how every
expanded note was reached. App replays are left out by default: they are not agent retrieval.

Migrated from R-VAULT-022, R-VAULT-023, R-VAULT-037 and R-VAULT-047 of the earlier specification (SRC-17).
As built, the similar band is per model, and the curator's effectiveness analysis reads the query log rather
than `query_feedback` log lines.
