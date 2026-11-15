---
name: sdd-review
description: Use when the code review queue has a work item ready: assembles the review pack (change map, cited requirements, knowledge pack, checklist) for the reviewer.
---

# sdd-review

1. `sio-policy need review-policy agent-contract conventions`.
2. Delegate `review-packer` with the work item; it compares `work/<item>` with `main` and gathers the
   challenger's reports.
3. Present the pack; the reviewer decides. On acceptance, merge `work/<item>` into `main`.

Agents: start `review-packer` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
