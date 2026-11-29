---
id: TC-6
title: Token length
verifies: [C2]
---

No automated test yet. Check: `python3 -m specitout.issues.server --token short` prints `{"error": "token must be at least 16 characters"}` and exits 2.
