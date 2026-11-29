---
id: F-VAULT-4
title: Retrieval by meaning, kept optional
status: active
version: 0.2.0
rev: 0
page: FEAT.VAULT
slot: features
order: 4
source: [SRC-13, SRC-9, SRC-17, SRC-18]
reverse_engineered: true
hash: 10da2d9b20f5
---

G1: A paraphrased question misses notes that full-text search cannot match, but the client must keep working on a machine with no model installed.
C1: An optional embedder (`vg-embed`, installed by `SIO-Vault/scripts/setup_embedder.sh`) gives every heading-level chunk of every note a vector, kept in the index.
C2: With vectors, `context` seeds from the full-text and vector rankings fused by reciprocal rank, and names each match's best section.
C3: Each answer says when even the best match is only loosely related (`weak_match`), so the agent can treat it as "probably not in the vault".
C4: Without an embedder, every command still works with full-text retrieval and says so.
C5: A local model can write enrichment keys (a summary, questions, queries and aliases) per note, which are indexed as extra chunks and full-text terms; note text is sent only to a server on this machine unless the configuration allows another.
C6: An opt-in cross-encoder re-orders the top fused candidates of natural-language questions.
AC1: With no embedder installed, `context` answers with `retrieval.mode` `full-text` and a note naming why.
AC2: With an embedder, a paraphrase of a note's content finds that note and names its section.
AC3: `sio-vault vectors status` reports the embedder, the index's model, chunk counts and the thresholds in effect with their source.
AC4: `sio-vault enrich` refuses a server that is not on this machine unless `enrichment.allowRemote` is true.
A1: F-VAULT-5 (the near-copy check uses the same vectors); F-VAULT-8 (thresholds are calibrated with the harness).
