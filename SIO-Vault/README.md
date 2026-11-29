# SIO-Vault

The knowledge-vault graph for every agent session. Free, MIT.

- **Session start** (also after `/clear` and compaction): the vault's state, the configured vault path, and the
  `vault-retrieval` and `vault-capture` policies, injected as context; `bin/` is put on the PATH.
- **End of turn**: a nudge (never a block) when notes were captured today without a daily-log entry.
- **Commands**: `sio-vault` (alias `vg`) — the vault client, JSON output; `sio-ref` — the book reference
  client (EPUB tables of contents and PDF outlines, searched by section); `vault-policy [topic]` prints a policy.
- **Skills**: `vault-query`, `vault-capture`, `vault-maintain`. **Agents**: `vault-librarian`, `vault-scribe`, `vault-curator`.

The vault is the one named by `vault` in `~/.claude/specitout.json` (with `db`, `readOnlyPrefixes`, …).

## Optional components

- **Vector retrieval**: `scripts/setup_embedder.sh` builds `vg-embed` and fetches snowflake-arctic-embed-m-v1.5
  (0.13; `--model bge-small` for the 0.12 model), then `sio-vault vectors build`. Without it, full-text only.
- **Enrichment keys**: `sio-vault enrich` has a local model (LM Studio, OpenAI-compatible, loopback only) write
  retrieval questions, queries and aliases per note into `<index>-keys.jsonl`; captures and session start
  generate keys for new notes when a configured model (`enrichment.models`) is already loaded.
- **Book references**: set `ref.root` (the library folder) and optionally `ref.exclude` in
  `~/.claude/specitout.json`, run `scripts/setup_ref.sh` for PDFs (macOS, PDFKit), then `sio-ref build`.

## Enabling

SIO-Vault is meant to be enabled **globally** (user scope); SpecItOut and VibeItOut are enabled **per project**
in the project's `.claude/settings.json`:

```json
{ "enabledPlugins": { "specitout@specitout-plugins": true } }
```

```bash
claude plugin marketplace add <path>/SpecItOut-Plugins/release     # after ../build.sh
claude plugin install sio-vault@specitout-plugins --scope user
```

## Source of truth

SIO-Vault is the **only** home of the vault skills, agents, policies, hooks and commands in the SpecItOut
plugins; SpecItOut and VibeItOut rely on it and carry none of them. SIO-Vault is independent and works
standalone: it takes nothing from the repository's `shared/` and defines no coding policy (capture and retrieval
only). The one part not written here is the vault client's Python package, which `../build.py` bundles from the
repository's `runtime/` into the release (`scripts/build_sio_vault.py`); this folder is sources only.

## OpenCode

OpenCode 2.x has no plugin bundle like Claude Code's; `bin/sio-vault-opencode` puts each part where
OpenCode reads it (global, as SIO-Vault is a user-scope plugin):

| Claude Code | OpenCode | Installed as |
|---|---|---|
| SessionStart hook (vault state + policies) | `hosts/opencode/sio-vault/server.ts`: vault state added to every model call's system prompt; policies through `instructions` | symlink `~/.config/opencode/plugins/sio-vault`; `instructions` entries |
| Stop hook (log reminder) | the same plugin: a capture check after 15 tool calls without a vault write (`SIO_VAULT_CAPTURE_AFTER`), a log reminder after captures | (plugin) |
| `bin/` on the PATH | the plugin's `shell` hook | (plugin) |
| skills | `skills` config entry → `skills/` | `opencode.json` |
| agents | converted to OpenCode 2.x front matter | `~/.config/opencode/agents/vault-*.md` |

`sio-vault-opencode --check` reports what is missing or stale; `--uninstall` removes it. Run it again after
updating the plugin. The global `AGENTS.md` block comes from SpecItOut's `check_setup.sh --repair --host opencode`.

