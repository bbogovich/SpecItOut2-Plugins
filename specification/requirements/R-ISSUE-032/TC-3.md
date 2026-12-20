---
id: TC-3
title: No gate without a pack, with an exemption, or without the library
verifies: [C6, C7]
---

`runtime/tests/test_issues_design_gate.py`: with no `mockups` key, with `mockup: none — reason` on the screen, with a `.mockitdown` file in its folder, with the screen retired, and in a project with no design tier, the creation at `ready` and the enqueue succeed; with the documents library made unimportable, they succeed and the result carries `design_gate` starting `unavailable:`.
