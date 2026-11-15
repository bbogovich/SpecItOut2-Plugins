---
name: sdd-review-issues
description: Use when the developer asks to review a project's issues — listed ids or all at triage or feedback-provided — or what to work on next. Plans the queue, then reviews each issue in order.
---

# sdd-review-issues

1. `sio-policy need issues-client lifecycle agent-contract`.
2. `sio issues sync --project <p>`; `sio plan` (waves, cycles, `next`). Asked only what is next: report
   `next` with its wave and stop. More than a handful open: delegate ordering to `queue-analyst`.
3. Queue one review run: `sio issues enqueue <ids…> --action review` and note the run id.
4. If `sio-delegate which triage` names a delegate, it takes the first pass (duplicates, missing
   information). For each issue in queue order: `sio issues start <id> --run <run>`; delegate
   `issue-reviewer` with the id and run (it triages every type and diagnoses bugs);
   `sio issues finish <id> --run <run> --result done --outcome <label>`.
5. Report each issue's label and the reviewer's one-line summary; bugs above the code continue in `sdd-correct`.

Agents: start `queue-analyst`, `issue-reviewer` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
