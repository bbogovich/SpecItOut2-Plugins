---
id: TC-2
title: Output, read-only index and stats
verifies: [C1, C2, C3]
---

With `SIO_REF_DB` naming a missing file, `sio-ref stats` prints `{"error": "no reference index at …"}` and
exits 1; `sio-ref read nosuch/0` on a built index exits 1; `sio-ref` with no command exits 2; after a build,
`stats` reports `books` equal to the catalog count. No automated test yet.
