---
id: TC-2
title: Function table and run refusals
verifies: [C1, C4, C6]
---

Check: `sio-delegate list` prints the thirteen functions; `sio-delegate run triage --prompt-file p.md` with
triage unset prints `"how": "session"` and exits 0; with `{"harness": "x"}` it exits 2 with the message. No
automated test yet.
