---
title: "Plugin packaging and shared infrastructure"
impl_version: 0.1.0
status: draft
updated: 2026-12-28
page_id: IMPL.PLUG
---

# Plugin packaging and shared infrastructure

Realizes **A-PLUG-1** – **A-PLUG-8**, stores **M-PLUG-1** – **M-PLUG-5**; requirements R-PLUG-001 –
R-PLUG-024; decisions ADR-PLUG-1 – ADR-PLUG-5.

## Modules

| Path | Responsibility |
|---|---|
| `build.sh`, `build.py` | The release builder (A-PLUG-1, R-PLUG-001 – R-PLUG-007): stage, rename, merge registries, run build steps and tests, strip, validate, release, write the marketplace. |
| `SpecItOut/scripts/build_plugin.py` | SpecItOut build step (A-PLUG-2, R-PLUG-008): agents from `src/agents/`, skills from `src/skills.py`, runtime bundle, skill checks, policy audit, smoke test. |
| `VibeItOut/scripts/build_vibeitout.py` | VibeItOut build step (R-PLUG-009): runtime bundle with `vio` messages, agents and skills, word budgets, policy audit, smoke test. |
| `shared/scripts/build_common.py` | The helpers the two build steps above share (A-PLUG-2): `front`, `gen_agents`, `check_agent_settings`, `bundle_runtime`, `words`, `generate_skills_agents`, `check_skills`, `policy_audit`. Staged with `shared/` and removed with the `build_*.py` scripts (`strip`), so never shipped. SIO-Vault takes nothing from it. |
| `SIO-Vault/scripts/build_sio_vault.py` | SIO-Vault build step (R-PLUG-010): the vault part of the runtime only, no `sio-policy` references, smoke test of the vault commands and hook. |
| `*/.claude-plugin/plugin.json`, `marketplace.json` | Manifests (M-PLUG-1) and the marketplace template (M-PLUG-3). |
| `shared/bin/_py.sh`, `shared/bin/sio-*`, `SpecItOut/bin/sio`, `SpecItOut/bin/sio-opencode`, `SIO-Vault/bin/sio-vault-opencode` | Launchers (A-PLUG-3, R-PLUG-011). |
| `SpecItOut/scripts/route.sh`, `SpecItOut/scripts/check_setup.sh` | Routing by project kind (R-PLUG-012) and the setup check (R-PLUG-013). |
| `shared/scripts/policy.py`, `shared/hooks/hooks.json`, `*/policies/registry.json` | Policy guard (A-PLUG-4, R-PLUG-015 – R-PLUG-019) and its registries (M-PLUG-2). |
| `shared/scripts/delegate.py` | Delegation runner (A-PLUG-5, R-PLUG-020, R-PLUG-021). |
| `shared/scripts/cost.py` | Cost recorder (A-PLUG-6, R-PLUG-022). |
| `runtime/specitout/hosts/opencode.py` | OpenCode installer (A-PLUG-7, R-PLUG-023). |
| `SpecItOut/hosts/opencode/specitout/server.ts` | OpenCode adapter: relays edits, patches and shell commands to the policy guard (A-PLUG-4, A-PLUG-7, R-PLUG-024). |
| `runtime/specitout/sio.py` | Client command line (A-PLUG-8, R-PLUG-014). |
| `shared/policies/agent-contract.md`, `delegation.md`, `dependencies.md` | The policies this area maintains: rules every agent run keeps, model allocation and delegation, third-party dependencies. |

## Build data flow

```mermaid
flowchart LR
  T["tests/test_*.py"] --> S
  SRC["SpecItOut/, VibeItOut/, SIO-Vault/"] --> S["assemble into release/.staging/PLUGIN"]
  SH["shared/"] -->|specitout, vibeitout; renamed for vibeitout| S
  S --> B["scripts/build_*.py --runtime runtime/"]
  RT["runtime/specitout"] --> B
  B --> PT["staged tests/"]
  PT --> ST["strip, claude plugin validate --strict"]
  ST --> SAME{"release/PLUGIN/VERSION exists?"}
  SAME -->|identical| KEEP[unchanged]
  SAME -->|different| FAIL[fail: bump the version]
  SAME -->|no| MOVE[move stage]
  KEEP --> CUR["current links to VERSION"]
  MOVE --> CUR
  CUR --> MP["release/.claude-plugin/marketplace.json"]
```

## Key symbols

| Symbol | Where | Notes |
|---|---|---|
| `PLUGINS`, `COMMANDS` | `build.py` | plugin id → (folder, takes shared/, build script); command prefix per plugin (`vio` for VibeItOut). |
| `CMD_NAME`, `rename_commands(rel, data, prefix)` | `build.py` | the command-name pattern (R-PLUG-003); `bin/sio*` paths renamed; `templates/` and non-UTF-8 untouched. |
| `assemble(plugin, src, use_shared, out, shared)` | `build.py` | copies own files, then shared files (renamed, passages selected), refuses a path in both, writes the merged registry. |
| `select_passages(rel, text, plugin)`, `ONLY_OPEN`, `ONLY_CLOSE` | `build.py` | a shared Markdown file (not under `templates/`) keeps a passage between `<!-- only: specitout|vibeitout -->` and `<!-- /only -->` only in the named plugin, without the marker lines; an unknown name, a nested, stray or unclosed marker raises `ValueError` naming the file and line (R-PLUG-003 C6, C7). |
| `merge_registry(own, shared, plugin)` | `build.py` | adds `origin`, applies `extend`, refuses clashes (R-PLUG-004). |
| `strip(out)`, `same_tree(a, b)`, `main()` | `build.py` | R-PLUG-005; byte and exec-bit comparison (R-PLUG-006); the sequence of R-PLUG-001. |
| `front(d, quote_nested)`, `gen_agents(root, version, gen_mark, meta_key, meta, load, quote_nested)` | `build_common.py` | front-matter writer and agent generation from `src/agents/registry.json`, `bodies/`, `shared/` (front matter `model`, `effort`, `autoCompactWindow` when given). `quote_nested` is the one difference between the plugins: SpecItOut JSON-quotes nested lists and strings holding a colon, VibeItOut writes them as they are. |
| `check_agent_settings(n, text)` | `build_common.py` | refuses an unknown model or effort and a window under 100000. |
| `bundle_runtime(root, runtime, rewrite, skip)` | `build_common.py` | copies `runtime/specitout` to `lib/specitout`; VibeItOut passes `rewrite=vio_names` (its `vio` messages; spelled in its own script, because `shared/` files are command-renamed when staged) and `skip=("mcp",)`. |
| `words(s)`, `generate_skills_agents(root, gen)`, `policy_audit(root)` | `build_common.py` | `generate_skills_agents` runs `src/skills.py`, writes `agents/<name>.md` for what `gen()` returns and reports `agents/*.md` missing from `src/agents/registry.json`; `policy_audit` runs `scripts/policy.py audit` and returns its FAIL lines (#24). |
| `check_skills(root, prefix, desc_budget, body_budget, max_lines)` | `build_common.py` | the skill front-matter loop (front matter, name equals folder, description); the plugin passes its own limits: VibeItOut `prefix="skills/"` and the word budgets (40/165 words, ~35/~150 in the message), SpecItOut the 80-line limit (#24). |
| `gen_agents(version)`, `check_agents(gen)`, `check_skills()` | both build steps | each plugin's agent front-matter block (`meta`) and policy-loading text (`load`) passed to the common generator; `check_agents` (the common settings check, plus description budgets in VibeItOut); `check_skills()` calls the common one with that plugin's limits. |
| `vio_names(text)`, `bundle_runtime(runtime)`, `smoke` | `build_vibeitout.py` | the `vio` rewrite and the VibeItOut call of the common bundle; launcher smoke test. |
| `bundle`, `stamp`, `verify`, `smoke` | `build_sio_vault.py` | `RUNTIME_FILES` and `RUNTIME_TREES`; `stamp` writes the plugin's version into each agent's `plugin_version`; `verify` refuses `NOT_SHIPPED` names (`sio-policy`, `sio-delegate`, `vio-delegate`, `agent-contract`) and a differing `plugin_version` (R-VAULT-002 C12); vault command smoke test. |
| `decide(ev)`, `normalize(ev)` | `policy.py` | host-neutral guard decision; tool-name aliases `TOOL_ALIASES`, path keys `PATH_KEYS`. For a shell command `decide` judges the simple commands that are not themselves a policy load (`policy_loads`): the governed topics among them, the refusal when a load and a command it governs share a line (R-PLUG-016 C8), the repeated-load refusal only when the line is nothing but a load (C3). |
| `simple_commands`, `policy_loads`, `LOAD_RE`, `PRELUDE_RE` | `policy.py` | the quote-aware split of a command line at `;`, `&`, `\|`, newline and parentheses; a simple command is a load when it is, after assignments and a folder prefix, `policy need|show` (also `policy.py`); `need` and `show` take `profiles` for the manifest's `implementation.profiles` (`expand`, R-PLUG-015 C7). |
| `NEED_RE`, `store()`, `ctx_dir()`, `mark()`, `loaded()`, `compact_cut()` | `policy.py` | `NEED_RE` finds the requests of the audit; marks under `policy-sessions/<session>/<agent>/`. `loaded` drops a subagent's marks older than `compact_cut`, the timestamp of the newest parsing `compact_boundary` line of its transcript (searched from the end of a memory-mapped file, R-PLUG-018 C9; 0.13 s on 100 MB). |
| `generated_prefixes`, `item_folder`, `is_pending_new`, `LEDGER`, `HISTORY`, `profile_exempt` | `policy.py` | the edit refusals of R-PLUG-017; `profile_exempt` keeps the profiles from housekeeping folders, documents, the folder of every tier of `docs.json` and top-level Markdown (C6). |
| `session_start`, `start_text`, `model_rule`, `reset`, `post_tool`, `audit` | `policy.py` | R-PLUG-018, R-PLUG-019. `reset` drops all of a session's marks on `clear` and main's on `compact`; `model_rule` prints the `models` overrides of `~/.claude/specitout.json` or that there are none (VibeItOut's own start line no longer repeats it); `post_tool` marks each simple command that is a load; `audit` also reports a skill or agent that uses, in a code span, a command a topic governs without requesting that topic (C8). |
| `cost`, `forge` | `shared/policies` | topics moved out of `delegation` (token cost; guards `sio-cost mark|record`) and `issues-client` (choosing a forge and forge sync; guards `sio issues forge|migrate|sync`) (R-LIFE-028 C8). |
| `FUNCTIONS`, `FN_DEFAULTS`, `DEFAULTS`, `RESUME`, `CONTRACT`, `PEER` | `delegate.py` | function table, the five shipped delegates (R-PLUG-020 C7), harness command templates, the result contract, the peer-review stance. |
| `who`, `mode_of`, `build_argv`, `execute`, `read_result` | `delegate.py` | `who` returns the delegate and its `source` (a key in `delegation`, null included, is `config`; an absent key takes `FN_DEFAULTS`); mode selection; argv with `{model}`, `{prompt}`, `{allowed}`, `{session}`; one run and its cost line. |
| `CMD_POS`, `MARK`, `RECORD`, `current_transcript`, `read_events`, `own_command`, `caller_of`, `windows`, `segments`, `tally`, `usd`, `costs_path` | `cost.py` | transcript discovery (`CLAUDE_CODE_SESSION_ID` first), per-request usage once (a request in the session's file belongs to it), the marks and records of every transcript with their result state, the calling record command (R-PLUG-022 C5: inside Claude Code without `--transcript`, `cmd_record` re-reads the transcripts every 0.25 s for up to 10 s until `own_command` finds a pending record with the same `--issue` and `--dry-run`, else exits 1 recording nothing; elsewhere `caller_of`), marks and records taken only at the start of a simple command (`CMD_POS`, C16), the events a record covers without overlap (C11-C13), splitting at marks, pricing, costs file location. |
| `convert_agent`, `Installer.plugin_link/agents/config_entries` | `opencode.py` | R-PLUG-023. |
| `targets`, `absolute`, `inProject`, `before`, `after` | `server.ts` | `targets` reads the files an `edit`, `write` (`path`, then `filePath`) or `patch` (the header lines of `patchText`) names; `absolute` expands `~` and resolves against the session's folder (`ctx.location.directory` in OpenCode 2, `directory` in OpenCode 1); `before` asks `policy.py guard` for each and throws the reason of the first refusal, or refuses an edit that names no file when `inProject` (R-PLUG-024). |
| `_Parser`, `run(argv)`, `main(argv)` | `sio.py` | usage errors as exceptions; one JSON document per call (R-PLUG-014). |

## Configuration

- `~/.claude/specitout.json`: `delegation.<function>` (`harness`, `model`, `mode`; null turns a default off), `models.<agent>` (null or an alias: `opus`, `sonnet`, `haiku`, `fable`; `MODEL_ALIASES` in `stages.py`),
  `harnesses.<name>.command`, `pricing.<model>` (dollars per million tokens), `tokens` (written by
  `sio config --set-token`, mode 0600).
- `.specitout/sdd.json`: `kind` (routing, R-PLUG-012), `implementation.profiles` (guard, R-PLUG-017.C6).
- `.specitout/docs.json`: `docs` and each tier's `docs_prefix` (generated paths), `ledger.costs` (costs file).
- Environment: `SPECITOUT_PYTHON`, `SPECITOUT_SRC` (launchers); `SPECITOUT_DATA`, `CLAUDE_PLUGIN_DATA`,
  `CLAUDE_ENV_FILE` (guard); `SPECITOUT_VIBEITOUT_ROOT`, `SIO_ROUTE_PRINT` (routing); `SPECITOUT_EXAMPLES`
  (tests); `OPENCODE_CONFIG_DIR`; `SIO_PRETTY`.

## Files written

`release/` (M-PLUG-3); per project `.specitout/delegations/<id>/` (M-PLUG-4), `.specitout/.gitignore`,
`.specitout/costs.jsonl` or the ledger's costs file (M-PLUG-5) and its `index.md`; the guard's marks under
`~/.cache/specitout/policy-sessions/` (or the plugin data folder); `~/.local/bin/sio*` wrappers and the managed
block of the host's global instructions file (only with `check_setup.sh --repair`); OpenCode's `plugins/`,
`agents/` and `opencode.json`.

## Error handling

The release builder collects failures and releases nothing until every plugin passes (R-PLUG-001.C7,
R-PLUG-006.C4). The policy hooks catch every exception and allow the call (R-PLUG-018.C7). The OpenCode adapter
also allows the call when the guard itself fails, but refuses an edit whose input names no file (R-PLUG-024.C4). The client turns
every error into JSON (R-PLUG-014). The delegation runner records failures in `status.json` rather than
raising (R-PLUG-021.C4, C5).

## Tests

| Test | Covers |
|---|---|
| `tests/test_build.py` | `assemble`, `merge_registry`, `strip`, `same_tree` on scratch folders (R-PLUG-002, R-PLUG-004 – R-PLUG-006); passages for one plugin and their failures (R-PLUG-003 TC-3); SIO-Vault's `verify` and `stamp` (R-VAULT-002 TC-4); every agent's model, effort and window against the tables, the `check_agents` refusals, the forked skills' front matter, the routing rules (listed override, not `source`) and that no skill asks for a model lookup (R-PLUG-008, R-PLUG-009, R-LIFE-024, R-VIBE-024). Run by `build.py` before staging. |
| `SpecItOut/tests/test_policy_guard.py` | hooks, host-neutral commands, other hosts' tool names, edit refusals, profiles, loads that do not cover their line, `profiles`, tier folders, compaction in a subagent (a transcript with and without a boundary, 100 MB), the model rule, the audit of governed commands and the `cost` and `forge` topics (R-PLUG-015 – R-PLUG-019, R-LIFE-028). Needs the example specification (`SPECITOUT_EXAMPLES`). |
| `SpecItOut/tests/test_delegate.py` | modes, defaults and their sources, model lookup, alias-only `models`, `config show|check|set`, a background run through needs-input to done with a stand-in harness (R-PLUG-020, R-PLUG-021, R-LIFE-021). |
| `shared/tests/test_commands.py` | staged into both plugins: every command, option, policy topic and skill the shipped policies, skills and agents name in code, checked against the plugin's own parsers (`<cmd> <verb> --help`; the policy tool's usage text, which has no parser) (R-LIFE-028 C7). Before the fixes it found `sio config --set-token` (SpecItOut) and `vio config set` ×2, `vio plan` and `vio-policy need architecture` (VibeItOut). |
| `SpecItOut/tests/test_launchers.py` | every staged launcher through a symlink, `route.sh`, `check_setup.sh --repair`, no context block for host `claude`, the template without a personal path, `sio config --set-token` reaching the client (R-PLUG-011 – R-PLUG-013, R-LIFE-025). Runs only in the build's staging folder, where the plugins are siblings. |
| `SpecItOut/tests/test_opencode_adapter.py` | the shipped `server.ts` loaded in Node or Bun with a stand-in plugin host: OpenCode 2 and 1 inputs, patches, relative and `~` paths, unknown inputs (R-PLUG-024). Prints `SKIPPED` when neither runtime can load it. |
| `runtime/tests/test_opencode_host.py` | agent conversion, global and project installs, hand-written agents (R-PLUG-023). |
| `runtime/tests/test_issues_local.py` (`TestCliContract`) | JSON on stdout for success, errors and usage (R-PLUG-014). |

The plugin tests run against the staged plugin during `./build.sh`; `runtime/tests` is run separately
(`cd runtime/tests && python3 -m unittest discover -p 'test_*.py'`), not by the build.

## Known debt

- `build.py` checks `marketplace.json` for missing entries only after the new versions have been moved into
  `release/`, so that failure leaves the releases in place without a marketplace update (R-PLUG-007.C3).
- A subprocess exceeding the 900-second limit in `build.py` raises an uncaught `TimeoutExpired` instead of
  being reported as a failure.
- `rename_commands` and the release step have no automated tests. The cost recorder has `SpecItOut/tests/test_cost.py` (R-PLUG-022 TC-2, TC-3, TC-4); inside Claude Code a command line the host writes late is waited for (ten seconds, then an error to run it again), and without `CLAUDECODE` the record falls back to the session's. `SpecItOut/tests/test_delegate.py` also checks that the delegation policy names each `FN_DEFAULTS` default and that `sdd-implement` mentions `external`.
- The SIO-Vault build step smoke-tests the developer's real vault, so a build on a machine without one fails.
- `shared/bin/_py.sh` comments mention `scripts/build_plugin.sh` and `<repo>/python`, and
  `shared/policies/registry.json`'s `_comment` mentions `sync_shared.py`; neither exists any more.
- `sio config` goes to `scripts/stages.py`, so the client's own `config --set-token` is reachable only through
  `python -m specitout.sio config`.
- VibeItOut has no OpenCode launcher (`vio-opencode`).

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
| 0.0.2 | 2026-12-14 | Cost recorder symbols and tests as built (#2) |
| 0.0.6 | 2026-12-14 | Policy guard: load-only exemption, compaction in subagents, `profiles`, model rule, `cost` and `forge` topics, audit of governed commands (#8) |
| 0.0.7 | 2026-12-14 | `sdd-review-issues` collects `under-review` issues; `vibe-run` and `vibe-audit` wording for `held_by_health` and `audit_due` (#9) |
| 0.0.9 | 2026-12-14 | Passages for one plugin, the shared command test, SIO-Vault's own check, no context block for Claude Code (#10) |
| 0.0.9 | 2026-12-14 | The two plugin build steps share `shared/scripts/build_common.py` (front matter, agent generation, agent checks, runtime bundle); the one front-matter difference is a parameter (#18) |
| 0.0.10 | 2026-12-16 | The build steps also share generating skills and agents, the skill check and the policy audit; unused `shutil` imports dropped (#24) |
| 0.0.11 | 2026-12-28 | The OpenCode adapter reads `path` and `patchText`, uses the session's folder and refuses an edit that names no file (#45) |
