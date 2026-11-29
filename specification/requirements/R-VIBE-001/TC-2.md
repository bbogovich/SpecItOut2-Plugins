---
id: TC-2
title: Refused over an existing prototype
verifies: [C4]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_02_init_apply` (a second `vio init --apply` over the same directory exits 1 with an `error`) and `AdoptExisting.test_03_refuses_a_second_adoption`.
