---
name: sdd-verify
description: Use when implemented work must be checked against its requirements before a person signs it off, and to merge it once they have.
---

# sdd-verify

1. `sio-policy need test-first review-policy issues-client docs-sites conventions`.
2. `sio context <id>`; run the tests; confirm every cited clause has a passing test and that the
   `docs-sites` conditions for `verified` hold.
3. Delegate `challenger` with the issue id (it never sees the implementer's session).
4. Comment the result with a sources block; set `in-review`. Stop for the person's decision.
5. After a person applies `approved`: merge `issue/<id>` into `work/<item>` (`conventions`), set
   `verified`, then `sdd-capture`.

Agents: start `challenger` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
