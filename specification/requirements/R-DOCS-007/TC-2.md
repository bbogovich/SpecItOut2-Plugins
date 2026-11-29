---
id: TC-2
title: Mismatches are refused
verifies: [C2, C4, C5, C6]
---

Not yet automated: deleting `base.md` of an item with `CR-1.md` makes `check` report `change records exist but base.md is missing`; altering a `-` line of a record makes replay fail; a record diff whose context line differs fails with `patch context mismatch`. No automated test yet.
