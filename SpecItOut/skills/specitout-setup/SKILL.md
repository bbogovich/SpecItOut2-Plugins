---
name: specitout-setup
description: Use when installing, enabling, configuring or checking SpecItOut — the global context block, `~/.claude/specitout.json` (delegation, pricing), a host's setup — or when its skills, agents or commands seem missing.
---

# specitout-setup

1. `sio-policy need setup`.
2. `${CLAUDE_PLUGIN_ROOT}/scripts/check_setup.sh --host <claude|qwen|opencode> [project]` and
   `sio config check`. Report each problem with the exact command that fixes it.
3. To enable SpecItOut in this project only: `claude plugin enable specitout@specitout-plugins --scope project`.
4. A configuration change the developer asks for: `sio config show`, then
   `sio config set delegation.<function> '{"harness": …, "model": …}'` (or `null`), or
   `sio config set pricing.<model> '{"input": …, "output": …, "cache_read": …, "cache_write": …}'`;
   show the dry run, then `--apply`. `sio-delegate list` confirms delegation.
5. Run `check_setup.sh --repair` only when the developer asks.

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
