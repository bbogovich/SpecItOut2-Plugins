---
id: TC-6
title: Project lookup and identity
verifies: [C1, C9]
---

No automated test yet. Check: after a sync, `sio issues list --project <name>` run from another directory lists that project; the same project reached through a symlinked path reports the same `project` key.
