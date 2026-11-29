---
id: TC-1
title: Wrong worktree
verifies: [C3, C4, C5]
---

`VibeItOut/tests/test_vibe.py`: `DesignTier.test_03_hook_guards_design` — a Write to `<main>/design/usecases/UC-GEN-02/usecase.md` is denied, the same path in the docs worktree is not, and `<docs>/src/app.py` is denied.
