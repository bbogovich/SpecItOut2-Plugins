The bm25 all-terms-then-any-term order was measured better than query-coverage ranking on an independent set
of 131 questions, and four to seven times faster (ADR-VAULT-3); coverage stays available for measurement.

Migrated from R-VAULT-007, R-VAULT-008 and R-VAULT-014 of the earlier specification (SRC-17). As built, the
earlier coverage score is no longer the default (C1, C10) and the bm25 window is `max(4 × limit, 40)`.
