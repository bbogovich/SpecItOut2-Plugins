Embedding is the one task the standard library cannot do; it runs in its own process so the client keeps no
third-party dependency, and a missing embedder degrades retrieval instead of breaking it (ADR-VAULT-2).

Migrated from R-VAULT-027 and R-VAULT-043 of the earlier specification (SRC-17). R-VAULT-044's parity rule
(every embedder within cosine 0.9999 of the reference) is kept as the embedders' design: both read the
model's published files and share one tokenizer, but no automated parity check exists in the suite.

Figures and symbols carry little meaning for the embedder and drew unrelated vector neighbours (VP-31), while formula-dense notes ranked below thinner notes for their own topic (VP-34).

Only the embedder's input changes: full-text search still matches `0.397` or `hit@1`, and reading a note returns it as written. Because the hash is over the embedded text, a chunk the rule leaves as it was keeps its vector when the rule changes.
