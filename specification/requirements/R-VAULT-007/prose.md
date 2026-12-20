The bm25 all-terms-then-any-term order was measured better than query-coverage ranking on an independent set
of 131 questions, and four to seven times faster (ADR-VAULT-3); coverage stays available for measurement.

Migrated from R-VAULT-007, R-VAULT-008 and R-VAULT-014 of the earlier specification (SRC-17). As built, the
earlier coverage score is no longer the default (C1, C10) and the bm25 window is `max(4 × limit, 40)`.

Field weights alone did not keep a short note that mentions a phrase from outranking the notes titled with it (VP-45: "GUI history research", re-run ten times), and long multi-topic notes won all-terms matches (VP-15). Prefix expansion turned short proper nouns and numbers into matches on unrelated words (VP-38: "OPENSTEP 4.2" matched "rev 4"). Capture checks run `search --hybrid`, so a paraphrased existing note is found before a duplicate is written (VP-43).
