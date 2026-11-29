---
id: A-VAULT-8
title: HTTP server and watcher
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: elements
order: 8
level: module
realizes: [F-VAULT-10]
reverse_engineered: true
hash: de6c21969d11
---

P1: provides: `start_server(cfg, port, host)` — the loopback HTTP API (`runtime/specitout/vault/server.py`)
P2: provides: `watch_vault(cfg, debounce_ms)` — the polling watcher (`watch.py`)
U1: uses A-VAULT-3 — the served reads
U2: uses A-VAULT-4 — the served writes
U3: uses A-VAULT-6 — events of served queries, tagged `via: "serve"`
U4: uses A-VAULT-2 — the watcher's re-index
K1: The server MUST bind 127.0.0.1 unless `--host` names another address.
K2: The server and the watcher MUST keep stdout to their JSON event lines.
