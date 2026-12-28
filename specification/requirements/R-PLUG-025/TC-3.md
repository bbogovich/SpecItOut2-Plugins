---
id: TC-3
title: Host-neutral guard
verifies: [C7]
---

`sio-policy guard --bash "echo x >> F"` and `--edit F` exit 3 with the reason; with an invalid `.specitout/docs.json` both exit 3. The OpenCode adapter, with a stand-in host and a guard command that exits 1 or cannot start, refuses the call.
