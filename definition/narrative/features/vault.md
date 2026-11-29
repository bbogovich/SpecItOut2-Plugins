---
title: "Features: SIO-Vault knowledge vault"
def_version: 0.1.0
status: draft
updated: 2026-11-29
page_id: FEAT.VAULT
---

# Features: SIO-Vault knowledge vault

SIO-Vault keeps what agents work out — decisions, root causes, tool behaviour, derived facts — as plain
Markdown notes, and makes them the first place every session looks. A developer or an agent can:

- start every session with the vault's state and its two policies in context (F-VAULT-1);
- keep knowledge as typed, linked notes that a person can read and edit, indexed into a graph (F-VAULT-2);
- ask one scoped question and get the notes that answer it plus their linked context (F-VAULT-3), also by
  meaning when the optional embedder is installed (F-VAULT-4);
- record a finding mid-task with checks that keep the vault clean (F-VAULT-5), and repair or reorganise
  notes afterwards (F-VAULT-6);
- scope work by project (F-VAULT-7);
- measure retrieval from real use and feed it back into curation (F-VAULT-8);
- inspect the index and the graph's health (F-VAULT-9);
- keep the index in SQLite or PostgreSQL, serve it to the desktop app and keep it current (F-VAULT-10).

The client is `sio-vault` (alias `vg`); everything it prints is JSON. The book library client `sio-ref`
ships in the same plugin and is described under [Book references](references.md).

<!-- slot: features -->

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
