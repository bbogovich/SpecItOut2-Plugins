---
name: vibe-answer
description: Use when a VibeItOut prototype has questions waiting (issues at needs-clarification) or the developer answers one: records the answer and re-queues the issue.
---

# vibe-answer

1. `sio-policy need vibe-queue issues-client`.
2. `sio issues list --project . --label needs-clarification`; for each, show the question and its options
   (`sio issues comments <id>`), most blocking first.
3. Record the developer's answer as a comment (actor `human:<alias>` when they dictate it), label it
   `feedback-provided`, then `ready`, and `sio issues enqueue <id> --action implement --plan`.
4. When the answer changes what a feature or requirement says, run `vibe-change` with it instead.
5. Report what was re-queued and what still waits.

Tools: `sio`, `sio-docs`, `sio-policy` and `sio-cost` are this plugin's `bin/` commands; `sio-vault` comes from the VaultItOut plugin (on the PATH while VibeItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
