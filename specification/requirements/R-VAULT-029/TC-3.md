---
id: TC-3
title: config --init
verifies: [C7]
---

With `HOME` pointing at an empty folder, `sio-vault config --init` reports `created: true` and writes
`.claude/specitout.json`; a second run reports `created: false` and leaves it unchanged. No automated test yet.
