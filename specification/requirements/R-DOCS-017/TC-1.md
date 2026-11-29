---
id: TC-1
title: Locate
verifies: [C1, C2, C3]
---

`SpecItOut/tests/test_pins.py`: "<layout>: locate finds the use case from loose words, with the clause" (`locate "the user presses Return to add" --tier design` ranks `UC-GEN-01` first, listing `S2`). Not yet automated: `locate "a the"` stops with `locate needs a few words`. No automated test yet.
