---
id: R-VAULT-010
title: Handoff questions, brief answers and alternative phrasings
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 10
source: [F-VAULT-3]
constrained_by: [A-VAULT-3]
requires: [R-VAULT-009]
reverse_engineered: true
hash: ba38706e2b92
pins: [specification@0.7.1]
---

C1: A query that names a handoff (`handoff`, `re-entry`, `left off`, `leave off`, `last session`, `previous session`, `where did we`, `where were we`, `pick up where`) MUST, in `search` and in a hybrid `context`, match its subject (the query without its handoff words, plus the `--project` ids) against every note including daily logs, and return the matches newest first: those updated in the last 45 days before older ones, and within a day the daily log first.
C2: Such an answer MUST carry `recency` (the subject and the order) and, in `context`, `retrieval.mode` `recency`.
C3: `context --brief` (or `VG_BRIEF=1`, or `contextFormat: "brief"` in the configuration) MUST print only `queryId`, `query`, `retrieval` (mode, best similarity, weak match), `matches` (path, title, type, a status other than active, confidence, section, similarity, and a summary of at most 220 characters unless it restates the title), `linked` (path, title, `via` as `<relation> from <note>`, a summary of at most 140 characters), `hubs_skipped`, `hint` and `next`.
C4: The query log MUST record the full context answer whether or not `--brief` shaped what was printed.
C5: `context --also "A | B"` MUST seed from the question and up to three alternative phrasings, fused by reciprocal rank, and MUST report the answer as weak only when every phrasing is weak.
C6: `--entity-links` (or `VG_ENTITY=1`, or `entityLinking` in the configuration) MUST add to the fusion, as a third list, the notes whose short title (at most four words, at least two of them content words of six or more letters in all) the query contains word for word.
<!-- file: TC-1.md -->
---
id: TC-1
title: Handoff questions
verifies: [C1, C2]
---

`runtime/tests/test_vault_assessment_2026_11_25.py` `HandoffTests.test_handoff_question_returns_the_newest_daily_log_first`.
<!-- file: TC-2.md -->
---
id: TC-2
title: Brief answers
verifies: [C3, C4]
---

`runtime/tests/test_vault_assessment_2026_11_18.py` `BriefContextTests.test_brief_keeps_matches_and_links_but_not_edges`,
`test_brief_drops_a_summary_that_restates_the_title`, `test_config_can_make_brief_the_default` and
`test_brief_and_entity_links_are_switches_anywhere_on_the_line`. C4: after `context --brief`, the query log's
`query_results` for its id include the context nodes (No automated test yet. for that check).
<!-- file: TC-3.md -->
---
id: TC-3
title: Alternative phrasings and entity links
verifies: [C5, C6]
---

`runtime/tests/test_vault_assessment_2026_11_18.py` `EntityLinkTests.test_only_specific_short_titles_link`. C5: with vectors,
`context "<q>" --also "<p1> | <p2>"` reports `3 phrasings fused by reciprocal rank` in `retrieval.note`, and
`weak_match` is absent when one phrasing alone is strong (No automated test yet.).
<!-- file: prose.md -->
A handoff question is answered by the newest record of the subject, not by the best text or meaning match:
an older session's handoff about another project used to win. The brief form keeps what decides the next step
and drops the edge list, about half the tokens.
