---
id: TC-1
title: Missing mockup: error with a pack, warning without
verifies: [C1, C4, C5]
---

`SpecItOut/tests/test_design_tier.py`: a design tier fixture with one screen and no mockup. With `"mockups": {"pack": "swiftui"}` `check` fails with `SCR-…: no mockup and no exemption — draw it in the swiftui pack`; with no `mockups` key `check` passes and `coverage` lists the same message (pack `base`) and the once-per-tier warning; `"mockups": {"pack": "Swift UI"}` and `"mockups": "swiftui"` are check errors.
