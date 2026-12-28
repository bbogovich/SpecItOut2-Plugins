---
id: TC-1
title: Install, relay and worktree guard
verifies: [C1, C3, C4, C5, C6, C7]
---

`VibeItOut/tests/`: `vio-opencode --project <fixture>` then `--check` exits 0, and the adapter link resolves. With the stand-in host of R-PLUG-024 TC-1: an edit of `<main>/specification/x.md` and of `<docs>/src/app.py` is refused, with a `patch` too; an ordinary source edit with its policies loaded is allowed; every edit is refused after a freeze. The shell environment has the plugin's `bin/` first and `CLAUDE_PLUGIN_ROOT`; after a completed `vio-policy need` the topic is marked, and the compaction event clears it. `vio guard --edit` exits 0 and 3 for the same paths.
