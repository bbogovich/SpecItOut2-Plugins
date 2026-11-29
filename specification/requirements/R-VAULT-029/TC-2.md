---
id: TC-2
title: Precedence, file and defaults
verifies: [C1, C2, C3, C4, C6]
---

With `VG_CONFIG` naming a file `{"vault": "/a"}`, `sio-vault config` reports `/a`; with `VG_VAULT=/b` also
set, `/b`; with `--vault /c`, `/c`; with a file of `{` the command exits 2 naming the file; a file setting
`"readOnlyPrefixes": []` reports none; `VG_LOG_ENABLED=off` reports `logs.enabled` false. No automated test yet.
