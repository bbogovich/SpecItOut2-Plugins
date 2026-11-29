---
id: TC-5
title: Stale index and migrations
verifies: [C1, C8, C10]
---

No automated test yet. Check: with `issues.db` pointing at a read-only file, a write still exits 0 and reports `index: stale — run sio issues sync --reindex`; an index created without the `priority` column gains it on the next `sio issues list`.
