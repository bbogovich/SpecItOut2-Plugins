---
id: TC-3
title: The watcher
verifies: [C6]
---

Run `sio-vault watch --debounce 200` on a fixture vault, write a note, wait: a `reindex` line with `indexed: 1`
appears; delete a note: a `reindex-full` line appears. No automated test yet.
