---
id: TC-2
title: session-check, vocab and config
verifies: [C3, C8]
---

After a capture today and no daily log, `sio-vault session-check` returns `captured: 1, logged: false, ok:
false`; after `sio-vault log`, `caught_up: true, ok: true`. `sio-vault vocab` lists `depends-on` with weight 1.0
and inverse `required-by`. No automated test yet.
