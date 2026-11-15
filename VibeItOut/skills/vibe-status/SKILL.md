---
name: vibe-status
description: Use when the developer asks how a VibeItOut prototype stands: queue, run state, questions, health, versions, and what changed since they last looked.
---

# vibe-status

1. `sio run status` — run state, queue counts, questions, versions, issues since the last audit.
2. `sio health` — status and advice.
3. Since the developer last looked (the versions they name, or the last `sio run status` they saw):
   `sio-docs changes <from> <to> --tier definition` and `--tier specification` in the docs worktree.
4. Report in five lines or fewer: state, queue, questions waiting, health, what changed.

Tools: `sio`, `sio-docs`, `sio-policy` and `sio-cost` are this plugin's `bin/` commands; `sio-vault` comes from the VaultItOut plugin (on the PATH while VibeItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
