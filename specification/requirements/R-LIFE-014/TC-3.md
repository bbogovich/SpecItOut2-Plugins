---
id: TC-3
title: Refusals
verifies: [C2, C5]
---

No automated test yet. `sio source add --text x` without `--title` is refused; `sio source ingest --file missing.pdf`
is refused with `each must exist`; `sio source add --tier design …` in a project without a design tier is refused
naming the tiers it holds.
