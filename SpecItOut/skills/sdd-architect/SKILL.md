---
name: sdd-architect
description: Use when a feature change has local or global architectural impact, an `architecture` issue exists, elements, entities, decisions or views change, or drafts made in ArchItOut must be adopted.
---

# sdd-architect

1. `sio-policy need architecture change-control issues-client`.
2. Drafts made in ArchItOut: `sio change drafts`, then `sio change start <issue> <IDs…>` adopts them.
   Otherwise delegate `architecture-author` with the issue number: it drafts, promotes where a second
   requirement needs an item, records, and comments the impact.
3. Delegate `architecture-reviewer`; one revision round on failure.
4. `sio-docs suspects` lists requirements to revisit; set the issue `ready` and report.
5. Record cost (`sio-cost mark` / `sio-cost record`, policy `delegation`).

Agents: start `architecture-author`, `architecture-reviewer` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
