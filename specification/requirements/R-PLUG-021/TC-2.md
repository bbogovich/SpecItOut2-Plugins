---
id: TC-2
title: Harness commands and failures
verifies: [C3, C4, C6, C10, C11]
---

Check: `sio-delegate run peer-review --prompt-file p.md --dry-run` with `{"harness": "claude", "model":
"sonnet", "mode": "headless"}` prints a `command` starting `claude -p --model sonnet` and `"stdin": true`, and
no run folder appears; with `opencode` absent from the PATH a run ends `failed` with "opencode is not
installed"; `sio-delegate status nope` exits 2. No automated test yet.
