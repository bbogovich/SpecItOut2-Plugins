---
id: R-VAULT-005
title: The index is derived, and incremental
status: active
version: 0.10.10
rev: 2
page: VAULT.1
slot: reqs
order: 5
source: [F-VAULT-2]
constrained_by: [A-VAULT-2]
requires: [R-VAULT-004]
reverse_engineered: true
hash: 85c74bab5e5d
refs: [R-VAULT-022]
---

C1: The notes MUST be the only source of truth: `sio-vault index --full` MUST rebuild every row of the index from them.
C2: `sio-vault index` MUST index every `.md` file under the vault, skipping entries whose name starts with `.` and the configured `ignoreDirs`, and following no symbolic link.
C3: An incremental index MUST skip a note whose modification time is unchanged, and MUST NOT re-index a note whose content hash is unchanged, unless the note has no chunk rows and is not a hub.
C4: A whole-vault pass MUST remove from the index every note no longer on disk; `--paths P[,P]`, and the targeted index of a write command, MUST index only the named notes and remove nothing.
C5: A note that fails to index MUST be reported as `WARN <path>: <error>` on stderr and MUST NOT stop the index.
C6: `sio-vault index` MUST refuse a configured vault that is not a directory with the error `Vault not found: <path> is not a directory. …`, instead of indexing nothing.
C7: The result MUST report `indexed`, `skipped`, `removed`, `edges`, `annotated_edges`, `dangling`, `invalid_rel`, `legacy_rel`, `vectors`, `elapsed_ms`, `vault` and `db`, and the index MUST record `last_indexed` and `vault_path` in its meta (and `last_full_index` after a full pass).
C8: A whole-vault index MUST run as a full pass when the index has not yet derived keywords from vocabulary tags, when the enrichment key file in use differs from the one the index recorded, and when the inventory's project ids differ from those the index last derived projects with (R-VAULT-022.C11).
C9: The index schema MUST change only by additive migration, and a reader that opens an index with an older `schema_version` MUST migrate it once.
C10: A note larger than `maxFtsBytes` (default 524,288) MUST have its body cut to that many characters in the full-text index only.
C11: The index MUST hold the proposals ledger (one pseudo-note per proposal, path `@proposals/VP-<n>`) and the analysis reports and assessments (`@analysis/<file>`) as read-only notes that `search` and `context` return and mark `readOnly`, and every write command MUST refuse them.
