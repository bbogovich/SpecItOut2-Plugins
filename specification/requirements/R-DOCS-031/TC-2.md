---
id: TC-2
title: Bulk exemption
verifies: [C2, C3, C7]
---

`SpecItOut/tests/test_design_tier.py`: after a first release of three screens without mockups, `mockups exempt --missing --reason "later" --issue 6` writes `mockup: none — later` in a draft of each and records three `editorial` change records with summary `mockup exemption: later (#6)`; the tier VERSION is unchanged until `release`. Each refusal of C3 leaves every item and draft unchanged.
