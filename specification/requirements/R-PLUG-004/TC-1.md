---
id: TC-1
title: Merge with origins and extend
verifies: [C1, C2, C4, C6]
---

`tests/test_build.py`: "registry merged with origins and extend" (shared topic `common` has origin `shared`
and paths `["a/", "b/"]`, own topic origin `plug`), "source registry untouched". C2: the scratch registry's
`_comment` and `version` appear in the staged one (check by reading it; not asserted).
