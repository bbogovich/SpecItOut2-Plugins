---
id: TC-1
title: Generated rows and versions
verifies: [C1, C2, C3]
---

Every `check` after a release in `SpecItOut/tests/test_first_release.py` compares the rebuilt pages, including generated rows, with the built ones. Not yet automated: after releasing an item placed on page `DOCS.1` at 0.3.0, the page gains a row `| 0.3.0 | <date> | New R-…: … |` and `spec_version: 0.3.0`. No automated test yet.
