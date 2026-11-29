---
title: "Features: Book references (sio-ref)"
def_version: 0.2.0
status: draft
updated: 2026-11-29
page_id: FEAT.REF
---

# Features: Book references (sio-ref)

`sio-ref` gives agents the developer's own book library as a reference: a model-free index of every EPUB and
PDF, built from each book's table of contents (F-REF-1), and commands to search, browse and read the sections
that answer a question, fenced as untrusted text and cited (F-REF-2). It ships with the SIO-Vault plugin and
is asked for general techniques and concepts, while the vault holds what was worked out in the project.

### F-REF-1 — An index of the developer's book library

**Problem.** The vault holds what was worked out in this project; the general knowledge behind it sits in
books nobody can grep.

**Change.** A two-level index (catalog, then each book's contents) with full text per section. The session
agent is the reasoning model: it reads the catalog or a table of contents and picks sections (ADR-REF-1).

### F-REF-2 — Find and read book sections as cited, untrusted text

**Change.** Search, browse and read commands that print JSON, and a separate passage of the retrieval policy
(in `SIO-Vault/policies/vault-retrieval.md`) that can be withdrawn on its own.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
