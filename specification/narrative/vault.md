---
title: "SIO-Vault knowledge vault"
spec_version: 0.1.0
status: draft
updated: 2026-11-29
page_id: VAULT.1
---

# SIO-Vault knowledge vault

What `sio-vault` and the SIO-Vault plugin do, clause by clause. The requirements fall into six groups:

| Group | Requirements |
|---|---|
| Sessions and the CLI contract | R-VAULT-001 (hooks), R-VAULT-002 (policies, skills, agents), R-VAULT-003 (JSON output, flags, launchers), R-VAULT-029 (configuration) |
| The graph and its index | R-VAULT-004 (note format, vocabulary), R-VAULT-005 (indexing), R-VAULT-027 (store), R-VAULT-028 (HTTP API, watcher) |
| Retrieval | R-VAULT-006 (scopes), R-VAULT-007 (full-text ranking), R-VAULT-008 (what is left out), R-VAULT-009 (expansion, context), R-VAULT-010 (handoff, brief, phrasings), R-VAULT-011 (path, route), R-VAULT-012 (reading) |
| Retrieval by meaning | R-VAULT-013 (chunk vectors, embedder), R-VAULT-014 (hybrid seeds, weak match), R-VAULT-015 (enrichment keys) |
| Writing | R-VAULT-016 (capture, daily log), R-VAULT-017 (links), R-VAULT-018 (read-only areas), R-VAULT-019 (near-copies, superseding), R-VAULT-020 (edit, meta), R-VAULT-021 (reorganising), R-VAULT-022 (projects) |
| Measurement and health | R-VAULT-023 (query ids, feedback), R-VAULT-024 (event log), R-VAULT-025 (curation), R-VAULT-026 (health, inspection), R-VAULT-030 (proposals, evaluation harness) |

Every requirement here was written after the code it describes (`reverse_engineered: true`), and the
earlier specification's R-VAULT items it carries forward are named in each requirement's prose. Command names
use `sio-vault`; the `next` command and the hints the client prints still spell the alias `vg`, which runs the
same client. The components named as subjects are the elements of the
[architecture](architecture/vault.md).

<!-- slot: reqs -->

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
