---
name: vibe-run
description: Use to build a VibeItOut prototype's queue, or one issue: plays the queue, giving each ready issue to a fresh prototype-implementer, until it is empty, paused or stopped.
---

# vibe-run

1. `sio-policy need vibe-queue issues-client`.
2. `sio run play`. If it says to resume, `sio issues resume --project .` and recover the held issue as
   vibe-queue says.
3. Loop: `sio run next` names the next issue whose dependencies are done, or why there is none
   (paused, stopped, empty, blocked). Delegate `prototype-implementer` with the issue number and the run
   id; read its result line. A failed issue stays failed; `sio run next` moves on.
4. When it returns no issue, stop the loop. If `sio health` is amber or red, or an audit is due,
   suggest `vibe-audit`.
5. Report the issues done, failed and waiting on a question.

Agents: start `prototype-implementer` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs`, `sio-policy` and `sio-cost` are this plugin's `bin/` commands; `sio-vault` comes from the VaultItOut plugin (on the PATH while VibeItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
