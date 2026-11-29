---
id: TC-2
title: Vault unavailable
verifies: [C3, C8]
---

Replace `SIO-Vault/bin/sio-vault` in a copy of the plugin with a script that exits 1: `session-start` still
exits 0 and its context contains `UNAVAILABLE (sio-vault did not respond)`; `stop` exits 0 and prints nothing;
`vault_hook.py nosuchmode` exits 0 and prints nothing. No automated test yet.
