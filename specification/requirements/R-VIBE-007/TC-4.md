---
id: TC-4
title: Override for one run
verifies: [C8]
---

`play --allow-red` shows `allow_red` in `run status`; a pause and play keep it; after a stop with nothing held, a plain `play` starts a new run without it.
