**Context.** Vectors improve paraphrased questions markedly, but the dependency rule allows no model runtime in
the client.

**Decision.** A separate, optional embedder process, installed by `setup_embedder.sh`.

**Consequences.** Retrieval degrades gracefully; the embedders must stay interchangeable.

Migrated from R-VAULT-027 and R-VAULT-044 of the earlier specification (SRC-17).
