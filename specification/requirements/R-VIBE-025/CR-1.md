---
id: R-VIBE-025.CR-1
target: R-VIBE-025
kind: correction
version: 0.10.3
date: 2026-12-20
issue: 31
summary: "as built (#31): C5, health survives an unreadable design tier with mockups_unavailable; the pack advice is given only with a missing screen"
from: 5dae6551e78e
to: f399651fda2d
---

## Clauses

@ C5 insert after C4
+ When the design tier cannot be read (the documents library fails or prints something unreadable, or the tier does not load), `vio health` MUST still print its JSON with every other key, omit `mockups` and `screens_without_mockup`, add `mockups_unavailable` with the reason and no signal, and MUST NOT turn red for it.

## Files

```diff
--- a/TC-1.md
+++ b/TC-1.md
@@ -6,2 +6,2 @@
 
-`VibeItOut/tests/test_vibe.py`: a prototype whose design tier has one drawn and two missing screens and no pack gives `mockups` `{drawn: 1, exempt: 0, missing: 2}`, `pack` null, `screens_without_mockup` with both IDs, the two advice lines and a status no worse than amber from them; after `mockups exempt --missing`, the advice is gone; a prototype without a design tier has neither key.
+`VibeItOut/tests/test_vibe_health_mockups.py`: a prototype whose design tier has one drawn and two missing screens and no pack gives `mockups` `{drawn: 1, exempt: 0, missing: 2}`, `pack` null, `screens_without_mockup` with both IDs, the two advice lines and a status no worse than amber from them; after `mockups exempt --missing`, the advice is gone; a prototype without a design tier has neither key. The pack advice appears only while a screen is missing. An unreadable `docs.json`, a failing or unreadable `vio-docs mockups` and a missing docs worktree leave health working (C5), and a tier of 131 screens with no pack gives amber.
```
