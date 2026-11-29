---
id: A-VAULT-5
title: Vector layer, embedder and enrichment
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: elements
order: 5
level: module
realizes: [F-VAULT-4, F-VAULT-5]
decisions: [ADR-VAULT-2]
reverse_engineered: true
hash: 6344184056bd
---

P1: provides: `chunk_note`, `write_chunks`, `backfill`, `check_model`, `status`, `thresholds`, `query_prefix` (`runtime/specitout/vault/vectors.py`)
P2: provides: `Embedder` — the embedder process client (`embed`, `search`, `pairs`, `rerank`) — and `reranker`
P3: provides: `write_check`, `similar_to_draft`, `similar_unlinked`
P4: provides: `enrich.run`, `enrich.status`, `enrich.spawn_auto` and the prompt `enrich_prompt.md`
P5: provides: the embedders `SIO-Vault/native/vg-embed/main.swift` (macOS, Accelerate) and `SIO-Vault/native/vg-embed-py/vg_embed.py` (Linux, onnxruntime), installed by `SIO-Vault/scripts/setup_embedder.sh`
D1: owns: M-VAULT-4 (`chunks`, `note_vectors`) and M-VAULT-6 (the key file)
K1: The vector layer MUST NOT import a model library; embedding and vector scans run in the `vg-embed` process.
K2: An unavailable embedder MUST degrade retrieval to full text and MUST NOT fail a command.
K3: Note text MUST be sent only to a model server on this machine unless `enrichment.allowRemote` is true.
