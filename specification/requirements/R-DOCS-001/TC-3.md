---
id: TC-3
title: Tool keys and derived refs
verifies: [C6, C7]
---

`SpecItOut/tests/test_pins.py`: "repin within the tier clears that suspect and writes no record" — `pins` changes without a record and `check` still passes. Not yet automated: changing only `order` keeps the hash; a recorded clause citing `R-GEN-002` sets `refs: [R-GEN-002]`. No automated test yet.
