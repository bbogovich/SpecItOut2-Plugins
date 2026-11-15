---
name: sdd-design
description: Use when a feature needs its screens, components, flows or tokens designed, a design object revised, or design drafts made in MockItOut adopted, in a definition project.
---

# sdd-design

1. `sio-policy need design-objects change-control issues-client`.
2. Drafts made in MockItOut: `sio change drafts`, then `sio change start <issue> <IDs…>` adopts them
   (kept as they are). Otherwise delegate `design-author` with the issue number.
3. Delegate `ux-reviewer` (one revision round on failure), then `verdict-drafter` for the feasibility
   verdict, including architectural impact (none · local · global).
4. Set the issue `ready` and report; the Architect's verdict and the PO decide.
5. Record cost (`sio-cost mark` / `sio-cost record`, policy `delegation`).

Agents: start `design-author`, `ux-reviewer`, `verdict-drafter` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
