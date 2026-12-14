---
id: TC-2
title: Agent model, effort and context cap
verifies: [C3, C8]
---

`tests/test_build.py`: every agent that `gen_agents()` of `build_vibeitout.py` returns has `model` and `effort` in its front
matter, and `autoCompactWindow` exactly when the registry gives it; its agent check reports an unknown model, an unknown
effort, a missing effort and a window of 99999.
