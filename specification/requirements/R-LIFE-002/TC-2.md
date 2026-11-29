---
id: TC-2
title: Shared design repository
verifies: [C6, C7, C8]
---

`SpecItOut/tests/test_init_layouts.py`: `<prod>: joins the shared design`, `<prod>: no design repository of its own`, `the shared design reads
both definitions` and `a product's specification reads the shared design`. The refusal of a path without a design
tier, and of `--layout consolidated --design-repo`, has no automated test yet: each must exit non-zero with the
`--design-repo` message and write nothing.
