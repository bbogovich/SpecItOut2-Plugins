---
id: TC-7
title: vio routing and pretty output
verifies: [C4, C9]
---

C9: `VibeItOut/tests/test_vibe.py` `test_03_issues_and_run_control` runs `issues …` through `vio`. C4 has no automated test yet: `SIO_PRETTY=1 sio issues list` prints indented JSON.
