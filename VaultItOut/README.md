# VaultItOut

The knowledge-vault graph for every agent session. Free, MIT.

- **Session start** (also after `/clear` and compaction): the vault's state, the configured vault path, and the
  `vault-retrieval` and `vault-capture` policies, injected as context; `bin/` is put on the PATH.
- **End of turn**: a nudge (never a block) when notes were captured today without a daily-log entry.
- **Commands**: `sio-vault` (alias `vg`) — the vault client, JSON output; `vault-policy [topic]` prints a policy.
- **Skills**: `vault-query`, `vault-capture`, `vault-maintain`. **Agents**: `vault-librarian`, `vault-scribe`, `vault-curator`.

The vault is the one named by `vault` in `~/.claude/specitout.json` (with `db`, `readOnlyPrefixes`, …).

## Enabling

VaultItOut is meant to be enabled **globally** (user scope); SpecItOut and VibeItOut are enabled **per project**
in the project's `.claude/settings.json`:

```json
{ "enabledPlugins": { "specitout@specitout-plugins": true } }
```

```bash
claude plugin marketplace add <path>/SpecItOut-Plugins
claude plugin install vaultitout@specitout-plugins --scope user
```

## Source of truth

VaultItOut is the **only** home of the vault skills, agents, policies, hooks and commands in the SpecItOut
plugins; SpecItOut and VibeItOut rely on it and carry none of them. The one copied part is the vault client's
Python package, taken from the repository's `runtime/` by `scripts/build_vaultitout.py` (hashes in `shared.json`).

## OpenCode

OpenCode 2.x has no plugin bundle like Claude Code's; `bin/vaultitout-opencode` puts each part where
OpenCode reads it (global, as VaultItOut is a user-scope plugin):

| Claude Code | OpenCode | Installed as |
|---|---|---|
| SessionStart hook (vault state + policies) | `hosts/opencode/vaultitout/server.ts`: vault state added to every model call's system prompt; policies through `instructions` | symlink `~/.config/opencode/plugins/vaultitout`; `instructions` entries |
| Stop hook (log reminder) | the same plugin: a capture check after 15 tool calls without a vault write (`VAULTITOUT_CAPTURE_AFTER`), a log reminder after captures | (plugin) |
| `bin/` on the PATH | the plugin's `shell` hook | (plugin) |
| skills | `skills` config entry → `skills/` | `opencode.json` |
| agents | converted to OpenCode 2.x front matter | `~/.config/opencode/agents/vault-*.md` |

`vaultitout-opencode --check` reports what is missing or stale; `--uninstall` removes it. Run it again after
updating the plugin. The global `AGENTS.md` block comes from SpecItOut's `check_setup.sh --repair --host opencode`.

