---
name: sdd-issue-sync
description: Use when a forge-backed project has sync conflicts, refused changes, writes stuck pending, or the developer asks to sync issues with the forge.
---

# sdd-issue-sync

1. `sio-policy need issues-client`.
2. `sio issues sync --project <p>`; read the report.
3. Delegate conflicts needing judgement to `issue-sync-resolver`; a body or `approved` conflict goes to
   the developer.

Agents: start `issue-sync-resolver` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
