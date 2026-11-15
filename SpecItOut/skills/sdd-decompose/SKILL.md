---
name: sdd-decompose
description: Use when an approved requirement or feature change is to be built: cuts it into implementation issues, one per coherent slice, citing the clauses each implements.
---

# sdd-decompose

1. `sio-policy need issues-client conventions change-control lifecycle`.
2. `sio context <issue>`; `sio-docs lens <R-ID>` for each requirement.
3. Create the branch `work/<item>` from `main` (`conventions`).
4. One issue per slice: `sio issues create --type feature --spec-ref <R-ID.Cn>… --spec-version <v> --depends-on …`,
   at `ready`. Every `C` and `V` clause lands in exactly one issue.
5. Delegate `queue-analyst` to order them; report the work list from `sio plan`.

Agents: start `queue-analyst` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
