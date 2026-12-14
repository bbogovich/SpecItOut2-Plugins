---
name: vault-maintain
description: Index, inspect and repair the vault graph: when queries look stale or miss notes you know exist, after bulk note changes, or to check graph health.
---

# vault-maintain

1. `sio-vault vectors sync` (incremental catch-up) — or `sio-vault vectors build` (full) only on first access
   or after a curation run; never at session end.
2. `sio-vault doctor` and `sio-vault stats`; report problems in a short list.
3. For link curation, contradictions or duplicates, delegate to the `vault-curator` agent.

Agents: start `vault-curator` pass the `model` the session start lists as that agent's override, else none.

Tools: `sio-vault` (alias `vg`) and `vault-policy` are the SIO-Vault plugin's `bin/` commands (on the PATH while it is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
