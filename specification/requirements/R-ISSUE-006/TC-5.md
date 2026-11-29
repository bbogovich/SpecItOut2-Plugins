---
id: TC-5
title: Foreign checkout and identity
verifies: [C3, C5]
---

No automated test yet. Check: `git worktree add ../x issues` in the project, then any write fails naming `../x`; in a repository without `user.email` the branch commits are authored `SpecItOut`.
