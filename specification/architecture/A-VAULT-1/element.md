---
id: A-VAULT-1
title: sio-vault command-line client
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: elements
order: 1
level: module
realizes: [F-VAULT-2, F-VAULT-3, F-VAULT-5, F-VAULT-6, F-VAULT-9]
decisions: [ADR-VAULT-1]
reverse_engineered: true
hash: 7c65ecaeab64
---

P1: provides: `sio-vault <command>` (alias `vg`; `python3 -m specitout.vault`), one JSON object per run — `runtime/specitout/vault/cli.py` `main`
P2: provides: the flag parser `parse_argv` and the write-flag check `unknown_write_flag` (`WRITE_FLAGS`)
P3: provides: the dispatch of `config`, `vocab`, `vectors`, `enrich`, `feedback`, `proposals`, `projects`, `superseded` and the curation commands
U1: uses A-VAULT-3 — every read command
U2: uses A-VAULT-4 — every write command
U3: uses A-VAULT-5 — `vectors` and `enrich`
U4: uses A-VAULT-6 — query ids, the query log and the events written after each command
U5: uses A-VAULT-8 — `serve` and `watch`
K1: The CLI MUST print nothing on stdout but the command's JSON; progress and warnings go to stderr.
K2: The CLI MUST use only the Python standard library.
K3: The CLI MUST record and publish a command's events only after its output is written.
