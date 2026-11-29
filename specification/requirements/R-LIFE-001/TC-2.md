---
id: TC-2
title: Named layouts
verifies: [C2, C3, C4, C7, C8, C9]
---

`SpecItOut/tests/test_init_design.py`: `consolidated: kind lists the three document tiers`, `federated: a design repository`
(`<name>-Design` holds kind `design`), `standalone: one repository holds every tier` and `standalone: <d>/ beside
the code` (`definition/`, `design/` and `spec/` each hold `VERSION`). `--impl <path>` has no automated test yet:
check that `sio init --layout standalone --impl P` dry run lists every document tier's files under `P`.
