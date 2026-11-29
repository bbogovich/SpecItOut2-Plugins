---
id: TC-2
title: Named and single tiers
verifies: [C1, C2]
---

Every release in `SpecItOut/tests/test_first_release.py` names `--tier spec`. Not yet automated: `release --tier nope` stops with `release: no tier nope (tiers: …)`; a one-tier project releases without options. No automated test yet.
