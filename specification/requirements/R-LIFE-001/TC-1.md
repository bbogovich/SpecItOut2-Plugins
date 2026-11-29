---
id: TC-1
title: Custom grouping
verifies: [C1, C5, C6, C8]
---

`SpecItOut/tests/test_init_layouts.py`: the cases `custom: init`, `custom: two repositories` (`Kit` and `Kit-Definition`), `custom: the first
holds definition and design` (kind `["definition", "design"]`) and `custom: every tier needs a group` (a single
`--group definition` is refused with `no group holds`). A `--group` given with `--layout federated` being refused
has no automated test yet.
