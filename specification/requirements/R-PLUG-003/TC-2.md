---
id: TC-2
title: Renaming boundaries
verifies: [C3, C4, C5, C6]
---

Check: `build.rename_commands("policies/x.md", b"sio-policy need; sio-vault; sio_docs; sio.py; import sio; \\bsio\\s", "vio")`
returns `vio-policy need; sio-vault; sio_docs; sio.py; import sio; \bvio\s`; with a path under `templates/`
the bytes are unchanged; with prefix `sio` nothing changes. In a release, `release/vibeitout/current/policies/registry.json`
contains `\\bvio-docs` and no `\\bsio-docs`. No automated test yet.
