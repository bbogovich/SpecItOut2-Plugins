---
name: sdd-specify
description: Use when a new requirement must be drafted in a specification project — from intake, a requirement issue, or behaviour the specification does not cover yet. New requirements only; changes are sdd-revise.
---

# sdd-specify

1. `sio-policy need spec-format change-control issues-client`.
2. Delegate `spec-author` with the issue number: clauses, prose, test cases, placement.
3. Delegate `spec-reviewer` (independent; also checks clauses and prose agree); one revision round.
4. New items need no change record (they are drafts until released). Set the issue `ready`.
5. Record cost (`sio-cost mark` / `sio-cost record`, policy `delegation`).

Agents: start `spec-author`, `spec-reviewer` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
