---
id: TC-2
title: Validate
verifies: [C1, C2]
---

No automated test yet. With one open draft, `sio change validate` prints `ok: false` and lists it under
`open_drafts`; after `sio change record`, it prints `ok: true`, and `pending_records` lists the new record of a
pending item.
