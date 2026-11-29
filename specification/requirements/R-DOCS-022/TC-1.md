---
id: TC-1
title: Promote
verifies: [C1, C2]
---

Not yet automated: an element created with `new A-X-1 --within R-GEN-001 --collection architecture` and released, then `promote A-X-1 --summary shared` moves it to `architecture/A-X-1/` with `scope: global` and `CR-1.md` holding `@ meta.scope`; a second `promote A-X-1` stops with `A-X-1 is already global`. No automated test yet.
