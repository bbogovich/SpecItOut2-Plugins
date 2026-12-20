---
id: TC-3
title: Tags, pack and counts in coverage
verifies: [C7, C8, C9]
---

`SpecItOut/tests/test_design_tier.py`: a `.mockitdown` mockup tagging `E1` of a screen with `E1` and `E2` gives the warning for `E2` only; one with `@Screen(pack: "fluent")` in a tier whose pack is `swiftui` gives the pack warning; a tier with three screens (drawn, exempt, missing) and one retired screen prints `mockups: 1 drawn, 1 exempt, 1 missing of 3 screens`.
