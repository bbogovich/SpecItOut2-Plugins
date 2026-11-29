---
id: M-VAULT-5
title: Query transaction
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: entities
order: 5
reverse_engineered: true
hash: 68b85834c5ce
---

F1: queries: id · key, ts, command, query, args, keyword, retrieval, match_mode, ranking, store, returned, best_similarity, weak_match, duration_ms, session, actor, error — one query transaction
F2: query_results: query_id · key, path · key, rank, role (match|context), section, score, similarity, depth, via_rel — every returned note
F3: feedback: id, query_id, ts, returned, useful (JSON list), useful_count, none, absent, note, actor, question — one report
F4: reads: id, ts, session, path, section, query_id, rank, role, how (explicit|session|empty), actor — one `read`
F5: captures: id, ts, session, command, path, actor — one created note
R1: results, feedback: → queries (0..*), deleted with their query
I1: The tables MUST live in their own database (`logDb`), never in the index.
I2: Rows of actors whose name starts with `test` MUST be recorded but left out of reports by default.
