---
id: TC-2
title: Help, discovery from the docs worktree
verifies: [C4, C5, C7]
---

`VibeItOut/scripts/build_vibeitout.py` `smoke()` expects `vio run --help` and `vio health --help` to exit 0. `vio run status` run inside the docs worktree reports the prototype named in main's manifest (No automated test yet.).
