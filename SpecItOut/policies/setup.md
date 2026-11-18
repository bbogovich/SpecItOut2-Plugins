# Setup and global configuration

Once per machine and host; `scripts/check_setup.sh [--repair] --host claude|qwen|opencode` checks it and
`sio config check` checks the configuration file. Neither spends model tokens.

**The managed context block** in `~/.claude/CLAUDE.md` (Qwen Code: `~/.qwen/QWEN.md`; OpenCode:
`~/.config/opencode/AGENTS.md`) sits between `specitout:vault-policy` markers and is copied from
`templates/global-claude-md.md`. `--repair` adds a missing block and never overwrites a hand edit.

**`~/.claude/specitout.json`** holds `vault`, `db`, `port`, `readOnlyPrefixes`, `exclude`, `issues`,
`tokens`, `delegation` (per function: `null` or `{harness, model}`), `harnesses` (how to call qwen or
opencode) and `pricing` (USD per million tokens per model: `input`, `output`, `cache_read`,
`cache_write`). Change it with `sio config set <key> <json>` — a dry run until `--apply`. Forge tokens
are referenced, never written into it.

**Per project**: enable the plugin at project scope only (`claude plugin enable specitout@specitout-plugins
--scope project`); Qwen Code enables the extension per workspace; OpenCode lists the plugin in the
project's `.opencode/` through `sio-opencode --project <dir>` (adapter plugin, agents, skills); VaultItOut is
installed into OpenCode once, globally, with `vaultitout-opencode`.
