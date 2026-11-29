---
title: "Architecture: SIO-Vault knowledge vault"
spec_version: 0.1.0
status: draft
updated: 2026-11-29
page_id: ARCH.VAULT
---

# Architecture: SIO-Vault knowledge vault

Eight modules under `runtime/specitout/vault/` and `SIO-Vault/`. The CLI (A-VAULT-1) dispatches to the query
engine (A-VAULT-3) for reads and to the write path (A-VAULT-4) for writes; both rest on the graph index
(A-VAULT-2), and both use the vector layer (A-VAULT-5) when an embedder is installed. Every query is
recorded by the query log and telemetry (A-VAULT-6). The session integration (A-VAULT-7) puts the vault in
front of each Claude Code session; the HTTP server and watcher (A-VAULT-8) are the long-running processes.
The diagram is generated from the elements' `uses` clauses.

<!-- diagram: components page -->

<!-- slot: elements -->

## Stored entities

<!-- slot: entities -->

## Decisions

<!-- slot: decisions -->

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
