---
id: TC-1
title: Project discovery
verifies: [C1, C2, C3]
---

`VibeItOut/tests/test_vibe.py`: `AdoptExisting.test_02b_source_add_lands_on_the_docs_worktree` runs `sio source add` from both the main
worktree and the docs worktree and finds the same project. The error outside a project has no automated test
yet: run `sio env` in an empty temporary folder and expect a non-zero exit with that message.
