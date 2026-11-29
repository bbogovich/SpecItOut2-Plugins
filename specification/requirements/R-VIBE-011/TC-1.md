---
id: TC-1
title: Docs then code
verifies: [C2, C3, C4]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_05_commit_links_docs_and_code` — `docs_commit` equals the docs worktree's HEAD; the code commit has `Issue: #1`, `Docs: <that sha>` and, with the issue client, `Spec-Ref: R-EXP-001`; the docs commit has `Issue: #1`; both worktrees are clean.
