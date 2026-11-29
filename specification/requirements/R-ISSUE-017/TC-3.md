---
id: TC-3
title: Comment failures after release
verifies: [C8]
---

No automated test yet. Check by making the comment write fail (for example a lock held by another writer past `SPECITOUT_LOCK_TIMEOUT`) and confirming `cancel` still returns the cancelled entries with `comment_failures`.
