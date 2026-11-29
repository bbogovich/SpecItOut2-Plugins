---
id: TC-1
title: Items load from the tier; duplicate folders stop the tool
verifies: [C1, C2]
---

Every scenario of `SpecItOut/tests/test_first_release.py` and `SpecItOut/tests/test_pins.py` loads items created with `new` from nested collection folders. Not yet automated: two folders named `R-GEN-001` in one tier make any command stop with `duplicate item id R-GEN-001: …`, and a folder `x/.draft/R-GEN-002/requirement.md` is not loaded. No automated test yet.
