---
id: ADR-VAULT-2
title: Embedding runs in a separate process
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: decisions
order: 2
constrains: [A-VAULT-5]
reverse_engineered: true
hash: f60ccef4e30e
---

D1: Embedding, vector scans and reranking run in a separate embedder process that the client calls over JSON lines; the client never imports a model library.
O1: rejected: importing a Python model runtime (onnxruntime, numpy) into the client — a dependency tree every command would carry
O2: rejected: an embedding server reached over HTTP — one more process to keep running for every query
C1: consequence: the client runs with no embedder installed, on full text only, and says so.
C2: consequence: each platform needs its own embedder (`vg-embed` in Swift on macOS, a Python one in its own virtual environment on Linux) that must agree on vectors.
