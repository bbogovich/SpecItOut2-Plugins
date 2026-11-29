---
id: TC-5
title: Id mismatch and atomic writes
verifies: [C5, C7]
---

No automated test yet. Check: change `id:` in an issue file on the `issues` worktree and run `sio issues sync --reindex`; it fails with `frontmatter id … does not match filename`. Atomic writes: a write leaves no `.issue-*.tmp` file behind and the file is replaced by `os.replace`.
