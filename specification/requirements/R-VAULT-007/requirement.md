---
id: R-VAULT-007
title: Full-text ranking
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 7
source: [F-VAULT-3]
constrained_by: [A-VAULT-3]
decisions: [ADR-VAULT-3]
reverse_engineered: true
hash: 3265b8bb9a44
pins: [specification@0.7.1]
---

C1: `sio-vault search` MUST rank by bm25 by default: a pass requiring every term (each term matched as a prefix) first, and a pass accepting any term only when the first returns nothing after scope and filters.
C2: Each pass MUST rank a candidate window of `max(4 × limit, 40)` rows (default limit 12), with the scope applied inside the full-text query so the window holds only notes that can be returned.
C3: bm25 MUST weigh the indexed columns title 8, tags 6, headings 4 and body 1.
C4: A note's score MUST be its text score × its confidence weight (M-VAULT-3) × its status weight (active 1.0, draft 0.7, superseded 0.15, wrong 0.05) × its type boost × a recency factor falling from 1.0 for a note updated today toward 0.85.
C5: The text score MUST be the note's bm25 relative to the best in the pass; a note matched by tag alone MUST score 0.45, and a text match whose tags also match the term MUST have its text score multiplied by 1.6, capped at 1.
C6: The type boosts MUST be memory 1.35, decision 1.30, troubleshooting 1.25, toolchain 1.20, derived 1.10, concept 1.05, index 0.95, reference 0.90, daily 0.70 and 1.0 for any other type.
C7: A one-word term equal to a note's file name (with or without `.md`) or vault path MUST rank that note first, subject to every scope and filter.
C8: Scores MUST be rounded to three decimals, and ties broken by bm25 rank and then by path in a fixed collation, so the same query on the same index returns the same order.
C9: Each result MUST carry `terms_matched` of the query's `terms` (stopwords removed); the answer MUST carry `match_mode` (`all terms` when the top result covers every term, else `any term`) and `ranking`, and MUST set `weak_match` when no returned note covers more than one term of a several-term query.
C10: `VG_FTS_RANKING=coverage` (or `ranking: "coverage"` in the configuration) MUST rank instead by query coverage in one any-term pass over a window of at least 200 rows: the mean over the terms of 1.0 (found in title, tags or headings), 0.4 (body only) or 0, divided by `1 + ln(1 + words / 300)`, bm25 breaking ties.
C11: `VG_PHRASE_FIRST=1` (or `phraseFirst`) MUST try a capitalised multi-word name in the query as a phrase before the all-terms pass.
C12: A search without a term MUST be the error `search requires a term`.
