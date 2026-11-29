---
id: ADR-VAULT-3
title: Full-text seeds rank by bm25, all terms before any term
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: decisions
order: 3
constrains: [A-VAULT-3]
reverse_engineered: true
hash: ade6a7fd1fad
---

D1: Full-text seeds rank by bm25, a pass requiring every term first and a pass accepting any term only when the first finds nothing.
O1: rejected: one any-term pass ranked by query coverage — fewer answers in the top five on an independent 131-question set (55 against 69 with vectors), and four to seven times slower; kept as `VG_FTS_RANKING=coverage`
C1: consequence: `match_mode` says which pass answered, and an any-term answer can be flagged weak.
