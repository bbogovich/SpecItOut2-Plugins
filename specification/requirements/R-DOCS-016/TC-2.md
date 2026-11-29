---
id: TC-2
title: Changes and the map
verifies: [C4, C5, C6]
---

Not yet automated: after releases 0.2.0 (new `R-A`) and 0.3.0 (a revision of it), `changes 0.1.0 0.3.0` prints one `## R-A · new · …` block and `# 1 item(s) changed in (0.1.0, 0.3.0]`, `changes 0.2.0 0.3.0 --each` prints `## R-A.CR-1 · 0.3.0 · revision · …`, and `build` writes `primer/map.md` with a row for `R-A`. No automated test yet.
