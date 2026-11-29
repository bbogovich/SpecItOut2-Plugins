---
id: TC-2
title: Direction, minimum relevance and relation filters
verifies: [C3, C4]
---

From seed S with an outgoing `depends-on` (1.0) link to A and an incoming `explains` (0.8) link from B,
`neighborhood S --direction out` returns A only, B's `via` reads `S --explained-by-->` without it, and
`--rel nosuch` exits 2 with `Unknown rel or rel-group`. No automated test yet.
