---
id: TC-4
title: Stored tokens and error text
verifies: [C5, C8]
---

No automated test yet. Check: `sio config --set-token github=x` leaves `~/.claude/specitout.json` at mode 0600 with `tokens.github`, and its output has no token; a forge request answered 404 fails with `github GET /repos/... -> HTTP 404: …`.
