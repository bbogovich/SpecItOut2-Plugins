---
id: TC-5
title: Fusion beside an all-terms match; weak all-terms matches
verifies: [C4, C10, C11, C12]
---

To be written by #35 and #38 in `runtime/tests/`: with stub vectors, an all-terms full-text hit and a vector-only note at 0.30 seed only the hit; a vector-only note at 0.50 beside a any-term hit at 0.30 ranks first; an all-terms answer whose best similarity is below the level sets `weak_match`. C12 is checked by the replay report on #38.
