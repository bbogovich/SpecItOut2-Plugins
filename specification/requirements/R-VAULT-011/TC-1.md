---
id: TC-1
title: path
verifies: [C1]
---

On a fixture A → B → C, `sio-vault path A C` returns `hops: 2` and `path` `[A, B, C]`; `--depth 1` returns the
error `No link path within 1 hops`. No automated test yet.
