---
name: sdd-trace
description: Use to answer where an ID comes from or goes to, what changed between versions, which items are suspect, where coverage has gaps, or what requirements cost.
---

# sdd-trace

1. `sio-policy need conventions`.
2. `sio-docs lens <ID>` (stands on, realized by, owns) · `sio-docs show <ID> --history` · `sio-docs changes <from> <to>`
   · `sio-docs suspects` · `sio-vault context "<ID>" --keyword <project>` for the knowledge around it.
3. Coverage: `sio coverage --gaps [--area A]` — untested clauses, requirements with no test, not
   implemented, outdated, issues with no spec reference.
4. Cost: `sio-cost report --by requirement|issue|task|model`; `sio coverage --by-cost 10` puts tokens
   beside change count and ledger status. Costly with many changes points at the requirement (unclear,
   unstable); with few, at the code. Propose a revision or refactor as an issue; never decide it.
5. Answer with IDs and versions; no prose summaries of what the items already say.

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
