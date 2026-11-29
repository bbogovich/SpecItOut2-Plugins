---
id: TC-3
title: Page-plan and scoped items
verifies: [C4, C6]
---

`SpecItOut/tests/test_rename.py` creates `UC-GEN-01` with `new --tier design` and releases it. Not yet automated: its front matter has `maturity: stub` and `area: GEN` and no `page`; `new A-X-1 --within R-GEN-001 --collection architecture` writes `R-GEN-001/architecture/A-X-1/element.md` with `scope: R-GEN-001`. No automated test yet.
