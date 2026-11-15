---
name: sdd-implement
description: Use to build one ready implementation issue, or a diagnosed bug: tests from the specification first, then code, edge tests, docs and the ledger.
---

# sdd-implement

1. `sio-policy need issues-client docs-sites`.
2. Queue the run: `sio issues enqueue <id> --action implement`; note the run id.
3. Delegate `implementer` with the issue id and run id. It holds the entry, records the ledger,
   builds on `issue/<id>` red → green → expand, updates the site pages and finishes the entry.
   If `sio-delegate which docs-page` names a delegate, say so: the implementer drafts pages there.
4. A `failed` result with an ambiguity comment (`issues-client`): stop and report it.
5. Record cost (`sio-cost mark` / `sio-cost record`, policy `delegation`).

Agents: start `implementer` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
