---
id: TC-2
title: Within a tier
verifies: [C1, C2, C3]
---

`SpecItOut/tests/test_pins.py`: "same tier: the citer is suspect; a changed constrained item never makes its constraint suspect; a one-sided constrains is checked on the constrained item", "the two-sided constraint raises one suspect, on the constrained item"; `SpecItOut/tests/test_rename.py`: "a rename raises no suspect".
