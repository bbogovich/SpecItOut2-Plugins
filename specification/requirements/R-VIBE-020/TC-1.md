---
id: TC-1
title: Session-start line
verifies: [C1, C2, C3, C4]
---

Pipe `{"cwd": "<main>"}` into `python3 VibeItOut/scripts/vibe.py hook session-start`: the output's `additionalContext` starts "VibeItOut prototype" and names the docs worktree; with `cwd` outside a prototype, or input `x`, nothing is printed and the exit code is 0. `VibeItOut/hooks/vibe-hooks.json` registers the command with `timeout: 10`. No automated test yet.
