---
id: TC-2
title: Diagrams and builds at a version
verifies: [C4, C5, C6]
---

Not yet automated: a page with `<!-- diagram: components -->` and elements whose `U1: uses A-X-2 — reads` renders `A_X_1 -->|"reads"| A_X_2`; `build --at 0.2.0 --out <dir>` writes an item's clauses as recorded at 0.2.0. No automated test yet.
