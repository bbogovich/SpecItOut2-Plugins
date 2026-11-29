---
id: TC-2
title: Listening, statuses and quiet streams
verifies: [C1, C3, C5]
---

Start `sio-vault serve --port <free port>`: the first stdout line is the `listening` event with
`http://127.0.0.1:<port>`; `GET /health` answers 200 `{"ok": true, …}`, `GET /nope` 404, `GET /read?path=nosuch`
422 with `error`; no further output appears; SIGTERM ends it with exit 0. No automated test yet.
