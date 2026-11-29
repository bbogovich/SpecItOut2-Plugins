---
id: TC-4
title: Stop nudge and registration
verifies: [C7, C10]
---

With a fake `session-check` printing `{"captured": 2, "ok": false}`, `stop` prints one JSON object whose
`systemMessage` names `sio-vault log`; with `{"captured": 2, "ok": true}` or `{"captured": 0, "ok": false}`
it prints nothing. `SIO-Vault/hooks/hooks.json` lists `SessionStart` and `Stop`, each a `command` hook with
`"timeout": 15`. No automated test yet.
