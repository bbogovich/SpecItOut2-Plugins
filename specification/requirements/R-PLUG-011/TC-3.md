---
id: TC-3
title: Setting a forge token
verifies: [C5]
---

`sio config --set-token` with its arguments reaches the client's parser and not `scripts/stages.py`; `sio config show` still runs `scripts/stages.py`.
