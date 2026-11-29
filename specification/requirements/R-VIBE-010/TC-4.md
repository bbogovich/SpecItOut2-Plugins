---
id: TC-4
title: Other refusals
verifies: [C1, C2, C4, C6, C8]
---

A frozen prototype, a removed docs worktree, a broken `site.yml`, clean worktrees and `--code /elsewhere/x` each make `vio commit` exit 1 with the message of C1, C2, C4, C6 and C8. No automated test yet.
