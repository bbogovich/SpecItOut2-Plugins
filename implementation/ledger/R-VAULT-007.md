---
requirement: R-VAULT-007
title: Full-text ranking
status: implemented
version: 0.11.2
date: 2026-12-28
issue: 39
---

# R-VAULT-007 — Full-text ranking

<!-- written by `vio-docs ledger record`; never edit -->

| Version | Date | Status | Issue | Change in the code | Pages |
|---|---|---|---|---|---|
| 0.11.2 | 2026-12-28 | implemented | #39 | C16: search --hybrid (hybrid_search in query_context); on 170 baseline searches recall@3 0.663 -> 0.768, top-1 useful 0.463 both | [SIO-Vault knowledge vault](../narrative/architecture/vault.md) |
| 0.10.6 | 2026-12-21 | implemented | #36 | As built at 0.10.6: C1 names the C15 exception; TC-5 names test_vault_fulltext_ranking.py (C13-C15) | [SIO-Vault knowledge vault](../narrative/architecture/vault.md) |
| 0.10.0 | 2026-12-21 | implemented | #36 | C13: _field_factor scales the all-terms bm25 score from 0.4 (no term in title or headings) to 1.0 (every term); C14 is FTS5 bm25's own length normalisation; C15: whole_token terms (<=5 chars with a capital, or with a digit) are quoted without * in _fts_query, _terms_per_path and pgstore.tsquery | [SIO-Vault knowledge vault](../narrative/architecture/vault.md) |
| 0.2.0 | 2026-11-29 | implemented |  | Built before the specification was written; recorded at the specification's first release (as built) | [SIO-Vault knowledge vault](../narrative/architecture/vault.md) |
