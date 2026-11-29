---
id: TC-3
title: Help, pretty output and streams
verifies: [C3, C4, C5]
---

`sio-vault` alone exits 1 and `sio-vault help` exits 0, both printing text that starts `vg — vault graph CLI`;
`sio-vault stats --pretty` prints indented JSON; `sio-vault watch` prints a first line
`{"event": "watching", …}` and `sio-vault serve` a first line `{"event": "listening", …}`. No automated test yet.
