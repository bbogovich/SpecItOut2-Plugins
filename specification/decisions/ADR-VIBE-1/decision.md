---
id: ADR-VIBE-1
title: Documents on an orphan docs branch in a sibling worktree
status: active
version: 0.2.0
rev: 0
page: ARCH.VIBE
slot: decisions
order: 1
reverse_engineered: true
hash: 825d81506117
---

D1: A prototype keeps its documents on an orphan `docs` branch of the code's own repository, checked out as a worktree beside the code (`../<name>.docs`).
O1: rejected: the documents in a folder on main — every document edit would land in the code history, and nothing would keep agents' document and code work apart.
O2: rejected: a separate documents repository — a second remote to create, clone and keep in step, for a project expected to be short-lived.
C1: The guard (R-VIBE-021) refuses documents on main and code in the docs worktree.
C2: `vio commit` commits two worktrees and needs one lock over both indexes (R-VIBE-013).
C3: The site is published from the `docs` branch (R-VIBE-005).
