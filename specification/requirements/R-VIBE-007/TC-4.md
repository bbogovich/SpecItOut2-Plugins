---
id: TC-4
title: Override for one run
verifies: [C8, C9]
---

`play --allow-red` shows `allow_red` in `run status`; a pause and play keep it; after a stop with nothing held, a plain `play` starts a new run without it; `pause --allow-red` is a usage error.

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_10c_red_health_holds_features`.
