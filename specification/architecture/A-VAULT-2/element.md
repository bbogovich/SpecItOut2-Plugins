---
id: A-VAULT-2
title: Graph index and indexer
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: elements
order: 2
level: module
realizes: [F-VAULT-2, F-VAULT-7, F-VAULT-10]
decisions: [ADR-VAULT-1]
reverse_engineered: true
hash: 33d9fa67b19f
---

P1: provides: `index_vault(cfg, full, paths)` — the incremental and full index (`runtime/specitout/vault/indexer.py`)
P2: provides: `open_db` and the `Db` interface (`all`, `get`, `run`, `run_named`, `exec`, `transaction`) over SQLite (`db.py`) or PostgreSQL (`pgstore.py` on `pgwire.py`), chosen by `configure_store`
P3: provides: `parse_note`, `serialize_frontmatter`, `extract_tags`, `extract_keywords` (`frontmatter.py`) and the closed vocabulary `RELATIONS`, `NOTE_TYPES`, `CONFIDENCE`, `is_hub` (`semantics.py`)
P4: provides: `note_projects`, `write_index` and the inventory readers (`projects.py`)
U1: uses A-VAULT-5 — chunk and embed each note it indexes
D1: owns: M-VAULT-1 and M-VAULT-2 (tables `nodes`, `edges`, `tags`, `keywords`, `projects`, `issues`, `meta`, `node_fts`)
K1: Readers MUST proceed during a write (SQLite WAL); a writer waits up to 5 s for the lock.
K2: The index MUST be rebuildable from the notes at any time.
K3: One note that fails to index MUST NOT stop the index.
