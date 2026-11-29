---
id: TC-4
title: Workspace failures
verifies: [C8]
---

No automated test yet. Check: a workspace with one forge project whose forge is down and one local project; `sio issues sync --workspace W` exits 0, the failing project carries `error` and `status`, and the local one is reindexed.
