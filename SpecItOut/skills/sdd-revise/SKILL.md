---
name: sdd-revise
description: Use on a revision, correction or clarification issue in a specification or definition project, to draft the changed wording of each item it cites, with its impact, for a person to approve.
---

# sdd-revise

1. `sio-policy need change-control spec-format conventions issues-client`.
2. `sio context <issue>` and `sio-docs lens <ID>` for each cited item; `sio-docs suspects` for what cites them.
3. `sio change start <issue> <IDs…>`; edit each draft — clauses and prose together, labels kept.
4. Comment the impact: items citing the changed ones, and downstream projects that will receive intake.
5. Delegate `spec-reviewer`; `sio change record <issue> --kind <revision|correction|clarification> --summary …`;
   set `ready`.
6. Record cost (`sio-cost mark` / `sio-cost record`, policy `delegation`).

Agents: start `spec-reviewer` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
