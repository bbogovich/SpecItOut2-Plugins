---
id: TC-1
title: Health counts the screens
verifies: [C1, C2, C3, C4]
---

`VibeItOut/tests/test_vibe.py`: a prototype whose design tier has one drawn and two missing screens and no pack gives `mockups` `{drawn: 1, exempt: 0, missing: 2}`, `pack` null, `screens_without_mockup` with both IDs, the two advice lines and a status no worse than amber from them; after `mockups exempt --missing`, the advice is gone; a prototype without a design tier has neither key.
