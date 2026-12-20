---
id: TC-1
title: Listing the screens
verifies: [C1]
---

`SpecItOut/tests/test_design_tier.py`: a tier with a drawn, an exempt, a missing and a retired screen; `mockups` prints `pack` null, three entries with states `drawn` (with `file`), `exempt` (with `reason`) and `missing`, and counts 1, 1, 1.
