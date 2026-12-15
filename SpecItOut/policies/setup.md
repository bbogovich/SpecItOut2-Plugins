# Setup and global configuration

Once per machine and host; `scripts/check_setup.sh [--repair] --host claude|qwen|opencode` checks it and
`sio config check` checks the configuration file. Neither spends model tokens.

**The managed context block** is for Qwen Code (`~/.qwen/QWEN.md`) and OpenCode (`~/.config/opencode/AGENTS.md`):
Claude Code gets the vault rules from SIO-Vault's session start, and `~/.claude/CLAUDE.md` is never touched. The block sits
between `specitout:vault-policy` markers and is copied from `templates/global-claude-md.md`. `--repair` adds a
missing block and never overwrites a hand edit.

**`~/.claude/specitout.json`** holds `vault`, `db`, `port`, `readOnlyPrefixes`, `exclude`, `issues`,
`tokens`, `delegation` (per function: `null` or `{harness, model}`; an absent one takes its default: haiku for
`summarize` and `commit-message`, sonnet for `docs-page`, `test-scaffold` and `review-lint`, else the session), `models`
(per agent: `opus`, `sonnet`, `haiku`, `fable` or `null` for its own default), `harnesses` (how to call qwen or
opencode) and `pricing` (USD per million tokens per model: `input`, `output`, `cache_read`,
`cache_write`). Change it with `sio config set <key> <json>` — a dry run until `--apply`. Forge tokens
are referenced, never written into it.

**Per project**: enable the plugin at project scope only (`claude plugin enable specitout@specitout-plugins
--scope project`); Qwen Code enables the extension per workspace; OpenCode lists the plugin in the
project's `.opencode/` through `sio-opencode --project <dir>` (adapter plugin, agents, skills); SIO-Vault is
installed into OpenCode once, globally, with `sio-vault-opencode`.
