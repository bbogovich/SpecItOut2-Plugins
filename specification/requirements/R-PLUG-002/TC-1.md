---
id: TC-1
title: Assembly on scratch folders
verifies: [C1, C2, C3, C4, C5, C6]
---

`tests/test_build.py`: "own and shared files are staged", "shared README is not shipped", "caches are not
staged" (C1, C2); "a plugin without shared/ gets none of it" (C3); "a file in both homes is refused" (C4);
"exec bit kept" (C5); "source registry untouched" (C6).
