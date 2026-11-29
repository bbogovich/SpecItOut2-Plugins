---
id: R-VAULT-028
title: The HTTP API and the watcher
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 28
source: [F-VAULT-10]
constrained_by: [A-VAULT-8]
reverse_engineered: true
hash: c8d21c8612bc
---

C1: `sio-vault serve [--port N] [--host H]` MUST listen on 127.0.0.1 at `port` (default 4720, `VG_PORT`) unless `--host` names another address, print one line `{"event": "listening", "url", "vault", "db"}`, and stop cleanly on SIGINT or SIGTERM.
C2: `serve` MUST answer `GET /health`, `/context?q=`, `/search?q=`, `/node?path=`, `/neighborhood?seeds=`, `/route?from=&to=`, `/path?src=&dst=`, `/tags`, `/area`, `/recent`, `/read?path=`, `/tree`, `/stats`, `/doctor`, `/vocab` and `/config`, and `POST /capture`, `/memory`, `/trouble`, `/log`, `/link`, `/edit` and `/index` with a JSON body.
C3: Every response MUST be JSON with an `x-elapsed-ms` header and the status 200, 422 for a result carrying `error`, 404 for an unknown route, 400 for a malformed URL or 500 for an exception; a body over 2,000,000 bytes or one that is not JSON MUST be refused.
C4: The query routes MUST accept the CLI's scope and expansion options under snake-case names (`keyword`, `project`, `type`, `tag`, `area`, `status`, `limit`, `depth`, `rel`, `include_daily`, `include_hubs`, `include_excluded`, `include_stale`, `typed_only`, `hop_decay`, `keyword_expand`, `direction`, `skip`, `from_keyword`, `to_keyword`, `via_keyword`, `min_strength`, `min_link`, `min_relevance`, `seeds`), with the CLI's defaults.
C5: `serve` MUST write nothing to stdout or stderr per request.
C6: `sio-vault watch [--debounce MS]` MUST poll the vault's Markdown files every second, gather changes until none has occurred for the debounce time (default 1200 ms), re-index that batch, run a whole-vault pass when the batch indexed and skipped nothing (a deletion), and print one JSON line per event (`watching`, `reindex`, `reindex-full`, `error`, `stopped`).
