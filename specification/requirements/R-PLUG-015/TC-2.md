---
id: TC-2
title: Errors, show and list
verifies: [C2, C4, C5, C6]
---

VibeItOut's build step runs `bin/vio-policy list` (exit 0). Check: `sio-policy need nope` exits 2 with the
message and prints nothing on standard output; `sio-policy show issues-client --session x` twice prints the
policy both times; `sio-policy` alone exits 2. No automated test yet.
