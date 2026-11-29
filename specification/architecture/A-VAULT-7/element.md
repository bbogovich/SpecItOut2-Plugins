---
id: A-VAULT-7
title: Session integration
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: elements
order: 7
level: module
realizes: [F-VAULT-1]
reverse_engineered: true
hash: b7748fefc7b0
---

P1: provides: the `SessionStart` and `Stop` hooks (`SIO-Vault/hooks/hooks.json`, `SIO-Vault/scripts/vault_hook.py`) and the plain `context` mode for other hosts
P2: provides: `vault-policy` and the policies `SIO-Vault/policies/vault-retrieval.md` and `vault-capture.md`
P3: provides: the skills `vault-query`, `vault-capture`, `vault-maintain` and the agents `vault-librarian`, `vault-scribe`, `vault-curator`
P4: provides: the launchers `SIO-Vault/bin/sio-vault`, `vg` and `sio-ref` through `bin/_py.sh`
U1: uses A-VAULT-1 — `stats`, `vectors status`, `enrich status`, `session-check`, `vectors sync`, `enrich --auto`
K1: A hook MUST exit 0 on every path.
K2: Skills and agents MUST reach the vault only through `sio-vault`.
