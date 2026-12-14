---
id: TC-3
title: Compaction inside a subagent
verifies: [C3, C6, C9, C10]
---

Replay the hook events of agent `a1` with a transcript: after `show vibe-flow`, `vio commit` is allowed; append a `compact_boundary` record with a later timestamp: `vio commit` is denied, `need vibe-flow` is allowed, and after it `vio commit` is allowed. A transcript without a boundary, or none at all, changes nothing. A session start with source `compact` keeps `a1`'s marks and drops `main`'s. With `models.implementer` set, the start text names it; with none it says so. Both hooks together give the model rule once. One guard call on a 100 MB transcript stays under one second.
