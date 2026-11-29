---
id: TC-4
title: New items edit freely
verifies: [C8]
---

`VibeItOut/tests/test_vibe.py` `DesignTier.test_02_design_items_link_to_the_definition` and `SpecItOut/tests/test_pins.py` (`set_body` on new items) edit pending items in place, then `check` passes.
