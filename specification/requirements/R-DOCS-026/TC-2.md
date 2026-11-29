---
id: TC-2
title: States and diffs
verifies: [C1, C2, C3]
---

Not yet automated: after recording `R-GEN-001` at 0.2.0 and releasing a revision of it at 0.3.0, `ledger status --pending` prints `R-GEN-001 · outdated · ledger 0.2.0 · spec 0.3.0`, and `ledger diff R-GEN-001` prints `## R-GEN-001 · 0.2.0 → 0.3.0` and the changed clause. No automated test yet.
