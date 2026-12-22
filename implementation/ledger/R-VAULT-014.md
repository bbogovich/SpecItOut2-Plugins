---
requirement: R-VAULT-014
title: Hybrid seeds and the weak-match signal
status: implemented
version: 0.10.5
date: 2026-12-21
issue: 38
---

# R-VAULT-014 — Hybrid seeds and the weak-match signal

<!-- written by `vio-docs ledger record`; never edit -->

| Version | Date | Status | Issue | Change in the code | Pages |
|---|---|---|---|---|---|
| 0.10.5 | 2026-12-21 | implemented | #38 | weak_match by the best similarity, an all-terms match included; VG_WEAK removed; calibrate_thresholds.py --baseline (#38) | [SIO-Vault knowledge vault](../narrative/architecture/vault.md) |
| 0.10.5 | 2026-12-21 | implemented | #35 | C10, C11: _fusion_guard in query_context drops weak vector-only seeds beside an all-terms match and ranks candidates at or above the weak level first otherwise; replay top-1 useful 0.339 -> 0.339, recall@3 0.605 -> 0.621 | [SIO-Vault knowledge vault](../narrative/architecture/vault.md) |
| 0.10.0 | 2026-12-21 | implemented | #35 | C10, C11: _fusion_guard in query_context drops weak vector-only seeds beside an all-terms match and ranks candidates at or above the weak level first otherwise; replay top-1 useful 0.339 -> 0.339, recall@3 0.605 -> 0.621 | [SIO-Vault knowledge vault](../narrative/architecture/vault.md) |
| 0.2.0 | 2026-11-29 | implemented |  | Built before the specification was written; recorded at the specification's first release (as built) | [SIO-Vault knowledge vault](../narrative/architecture/vault.md) |
