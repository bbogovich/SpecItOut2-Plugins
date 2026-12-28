---
title: "Architecture: Plugin packaging and shared infrastructure"
spec_version: 0.11.0
status: draft
updated: 2026-12-28
page_id: ARCH.PLUG
---

# Architecture: Plugin packaging and shared infrastructure

Eight modules: the release builder and the per-plugin build steps produce the releases; the launchers, the
policy guard, the delegation runner, the cost recorder, the OpenCode installer and the client command line
ship inside them. The stored entities are the plugin manifest, the policy registry, the release folder, the
delegation run folder and the cost record.

#### A-PLUG-1 — Release builder

`build.py` at the repository root, with `build.sh` as its shell entry. It knows the three plugins, their source
folders, whether they take `shared/`, and their build-step scripts (`PLUGINS`), and the command prefix of each
plugin's copy of shared/ (`COMMANDS`).
`strip` removes every `scripts/build_*.py` from each staged plugin once its build step and tests have run; that is why the helper the SpecItOut and VibeItOut steps share is named `shared/scripts/build_common.py` and not otherwise.
The build steps of SpecItOut and VibeItOut call the same helpers of that file for the steps they have in common (generating skills and agents and finding orphan agent files, the skill front-matter check, the policy audit); what differs between the plugins is passed in as parameters (#24). The built release is byte-identical to what it was before the helpers were shared.

**Realizes.** F-PLUG-1, F-PLUG-2 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `./build.sh` and `python3 build.py`, building the three plugins into `release/` |
| P2 | provides: `assemble`, `rename_commands`, `merge_registry`, `strip` and `same_tree` (tested by `tests/test_build.py`) |
| U1 | uses A-PLUG-2 — each plugin's build step, run inside its stage |
| U2 | uses M-PLUG-1 — each plugin's version |
| U3 | uses M-PLUG-2 — the registries it merges |
| K1 | The release builder MUST use only the Python standard library. |
| K2 | The release builder MUST NOT write into the plugin source folders, `shared/` or `runtime/`. |
| K3 | The release builder MUST NOT ship any `scripts/build_*.py` of a staged plugin, including the shared `build_common.py`. |
| D1 | owns: `release/.staging/`, `release/<plugin>/<version>/`, `release/<plugin>/current`, `release/.claude-plugin/marketplace.json` (M-PLUG-3) |

---

#### A-PLUG-2 — Plugin build steps

One script per plugin, removed from the release after it has run. SpecItOut's and VibeItOut's generate agents
and skills; SIO-Vault's bundles only the vault's part of the runtime.
The two scripts keep only what differs: the agent front-matter block and policy-loading text, the skill budgets (VibeItOut's word budgets, SpecItOut's line limit) and
the smoke tests. What they share is `shared/scripts/build_common.py`, staged into both plugins and removed from them
with the build scripts, so it is never shipped; SIO-Vault's script is standalone and takes nothing from it. Where the
plugins differ in a shared step the difference is a parameter, not a silent unification: SpecItOut's agents JSON-quote
nested front-matter lists and strings with a colon (`quote_nested`), VibeItOut's do not; VibeItOut's runtime bundle
rewrites the command names its messages quote, with a function its own script spells (`rewrite`), and leaves out `mcp` (`skip`).

**Realizes.** F-PLUG-8, F-PLUG-2 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `scripts/build_plugin.py --runtime DIR` (SpecItOut), `scripts/build_vibeitout.py --runtime DIR` (VibeItOut), `scripts/build_sio_vault.py --runtime DIR` (SIO-Vault) |
| U1 | uses A-PLUG-4 — `scripts/policy.py audit` in the SpecItOut and VibeItOut stages |
| U2 | uses A-PLUG-3 — the staged launchers they smoke-test |
| U3 | uses `shared/scripts/build_common.py` — the helpers the SpecItOut and VibeItOut steps share (front matter, generating skills and agents with the orphan-agent check, agent checks, skill front-matter check with optional word budgets or line limit, runtime bundle, policy audit) |
| K1 | A plugin build step MUST run only inside its stage, never in the source tree. |
| K2 | A plugin build step MUST exit 1 when it found any problem. |
| K3 | A plugin's generated agents and skills MUST NOT change when a helper they share is moved or changed, unless the plugin's own sources change. |
| D1 | owns: the stage's `lib/specitout`, `agents/*.md` and `skills/` (generated) |

---

#### A-PLUG-3 — Launchers

The launchers are the plugins' only entry points for people and agents; Claude Code puts a plugin's `bin/` on
the PATH while it is enabled, and other hosts use the `~/.local/bin` wrappers.

**Realizes.** F-PLUG-3, F-PLUG-7 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `bin/sio-docs`, `bin/sio-policy`, `bin/sio-cost`, `bin/sio-delegate` and `bin/_py.sh` (shared/), `bin/sio` and `bin/sio-opencode` (SpecItOut), `bin/sio-vault-opencode` (SIO-Vault) |
| P2 | provides: `scripts/route.sh <command>` and `scripts/check_setup.sh [--repair] [--host H] [dir]` (SpecItOut) |
| U1 | uses A-PLUG-4 — `sio-policy` |
| U2 | uses A-PLUG-5 — `sio-delegate` |
| U3 | uses A-PLUG-6 — `sio-cost` |
| U4 | uses A-PLUG-7 — the `*-opencode` launchers |
| U5 | uses A-PLUG-8 — every `sio` command not handled by a script |
| K1 | The launchers MUST be POSIX shell scripts that work through symbolic links. |
| K2 | The launchers MUST use the plugin's bundled `lib/specitout` when it exists. |
| D1 | owns: the `~/.local/bin` wrappers written by `check_setup.sh --repair`; the managed block in the host's global instructions file |

---

#### A-PLUG-4 — Policy guard

`shared/scripts/policy.py` with `shared/hooks/hooks.json`; SpecItOut's OpenCode adapter
(`SpecItOut/hosts/opencode/specitout/server.ts`) relays to its `guard`, `record` and `start` commands.

**Realizes.** F-PLUG-4 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `sio-policy need&#124;show&#124;list&#124;audit&#124;guard&#124;record&#124;start` and `policy.py hook session-start&#124;pre-tool&#124;post-tool&#124;stop` |
| P2 | provides: `decide(event)`, the host-neutral decision used by the hooks and the `guard` command |
| U1 | uses M-PLUG-2 — the plugin's merged registry |
| K1 | An internal error in the policy guard's session-start, pre-tool, post-tool and stop hooks MUST allow the call; one in the protection hook (R-PLUG-025) MUST refuse it. |
| K2 | The policy guard MUST decide the same way for every host, after mapping the host's tool names. |
| D1 | owns: the session marks under `policy-sessions/` |

---

#### A-PLUG-5 — Delegation runner

`shared/scripts/delegate.py`. Subagent delegation happens in the session (the Agent tool); the runner only
answers which agent and model to use. External runs are processes it starts and records.

**Realizes.** F-PLUG-5 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `sio-delegate list&#124;which&#124;model&#124;run&#124;status&#124;wait&#124;answer&#124;runs` |
| U1 | uses A-PLUG-6 — the configuration reader, project root and costs path, and the cost record it appends |
| U2 | uses M-PLUG-4 — one run folder per external run |
| K1 | The delegation runner MUST give an external delegate write access only to its run folder. |
| K2 | The delegation runner MUST NOT block on a delegate's question: it ends the run `needs-input`. |
| D1 | owns: `.specitout/delegations/` |

---

#### A-PLUG-6 — Cost recorder

`shared/scripts/cost.py`. It reads Claude Code's transcripts under `~/.claude/projects/`.

**Realizes.** F-PLUG-6 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `sio-cost mark&#124;record&#124;session&#124;report` |
| P2 | provides: `config()`, `find_root(dir)`, `costs_path(root)` and `KEYS` for the delegation runner |
| U1 | uses M-PLUG-5 — the records it appends and reports |
| U2 | uses A-PLUG-8 — `bin/sio issues comment` for `--comment` |
| K1 | The cost recorder MUST NOT store state between calls; marks are read back from the transcript. |
| D1 | owns: the costs file (`.specitout/costs.jsonl` or the ledger's `costs` path) and the generated `index.md` beside it |

---

#### A-PLUG-7 — OpenCode installer

`runtime/specitout/hosts/opencode.py`, bundled into every plugin's `lib/specitout` (SIO-Vault included).

**Realizes.** F-PLUG-7 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `python -m specitout.hosts.opencode --plugin ROOT [--project DIR] [--config-dir D] [--check &#124; --uninstall]` |
| P2 | provides: `convert_agent(text, plugin, filename)` and `Installer` |
| U1 | uses M-PLUG-1 — the plugin's name |
| K1 | The OpenCode installer MUST NOT overwrite a file it did not generate. |
| D1 | owns: the `plugins/<name>` link, the generated agents and its entries in `opencode.json` |

---

#### A-PLUG-8 — Client command line

`runtime/specitout/sio.py`: the argument parser and dispatcher in front of the issue, notes, docs and
specification clients, which other areas specify.

**Realizes.** F-PLUG-3 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `python -m specitout.sio config&#124;issues&#124;notes&#124;docs&#124;spec …`, one JSON document per call |
| U1 | uses A-PLUG-3 — reached through `sio` (SpecItOut) and `vio` (VibeItOut) |
| K1 | The client command line MUST write exactly one JSON document to standard output on every path. |

## Stored entities

#### M-PLUG-1 — Plugin manifest (plugin.json)

`<Plugin>/.claude-plugin/plugin.json`, Claude Code's plugin manifest. Each plugin's `CHANGELOG.md` is bumped
with it.

| | Statement |
|---|---|
| F1 | name: string · key — the plugin id: `sio-vault`, `specitout` or `vibeitout` |
| F2 | version: string — the released version, e.g. `2.0.0-proposal.41` |
| F3 | description: string — what the plugin does |
| F4 | author, license, keywords — `license` is `MIT` |
| F5 | defaultEnabled: boolean — `false` for SpecItOut and VibeItOut (enabled per project) |
| F6 | hooks: path — VibeItOut's `./hooks/vibe-hooks.json` |
| R1 | released as: → M-PLUG-3 (1) — `release/<name>/<version>/` |
| I1 | A changed plugin MUST carry a new `version` before it is released. |

---

#### M-PLUG-2 — Policy registry (registry.json)

The policy registry. The source registries hold only their own topics; the release holds the merged one.

| | Statement |
|---|---|
| F1 | version: integer — `1` |
| F2 | topics: map · key topic name — each topic's `file` (in `policies/`), `summary`, optional `bash` (regular expressions on shell commands), `paths` (regular expressions on project-relative paths) and `profile` (an implementation profile topic) |
| F3 | origin: string — added by the build: `shared` or the plugin id |
| F4 | extend: map — in a plugin registry only: extra `paths` or `bash` for a shared topic |
| F5 | _comment: string — explanation for maintainers |
| R1 | merges: → M-PLUG-2 (1) — the shared registry (`shared/policies/registry.json`) into each plugin's (`<Plugin>/policies/registry.json`) |
| I1 | A topic name MUST be either shared or own, never both. |
| I2 | Every `policies/*.md` file MUST belong to exactly one topic. |

---

#### M-PLUG-3 — Release folder and marketplace

`release/` is git-ignored and registered as the `specitout-plugins` marketplace. The repository's
`marketplace.json` is its template, with sources pointing at the plugin folders.

| | Statement |
|---|---|
| F1 | release/<plugin>/<version>/ — one released plugin, without `tests/` or build scripts |
| F2 | release/<plugin>/current — symbolic link to the last built `<version>` |
| F3 | release/.claude-plugin/marketplace.json — `name` `specitout-plugins`, `owner`, `description`, `plugins[]` of `name`, `source` (`./<plugin>/<version>`) and `description` |
| F4 | release/.staging/<plugin>/ — present only during a build or after a failed one |
| R1 | lists: → M-PLUG-1 (3) — one marketplace entry per plugin |
| I1 | A `release/<plugin>/<version>/` folder MUST NOT change after it is first written. |

---

#### M-PLUG-4 — Delegation run folder

One folder per external delegation run.

| | Statement |
|---|---|
| F1 | prompt.md — the task plus the result contract, written by the delegation runner |
| F2 | result.md — written by the delegate: front matter `status` (`done`, `needs-input`, `failed`) and `summary`, then the result |
| F3 | question.md — written by the delegate instead of guessing |
| F4 | answer.md — written by `sio-delegate answer` |
| F5 | status.json — written only by the delegation runner: `state`, `function`, `harness`, `model`, `mode`, `access`, `issue`, `requirements`, `timeout`, `pid`, `session`, `started`, `finished`, `exit`, `tokens`, `error` |
| F6 | log.txt — the harness's standard output and error, appended per execution |
| E1 | state: queued · running · needs-input · done · failed |
| I1 | The folder name MUST be `<YYYYmmdd-HHMMSS>-<function>`, under `.specitout/delegations/`, which is git-ignored. |

---

#### M-PLUG-5 — Cost record

One line of `costs.jsonl` per task and model, written by `sio-cost record` and by the delegation runner.

| | Statement |
|---|---|
| F1 | date: string — `YYYY-MM-DD` |
| F2 | session: string — the transcript's session ID |
| F3 | harness: string — `claude` by default |
| F4 | issue: string or null |
| F5 | requirements: list of R-IDs |
| F6 | task: string — a marked task, `unmarked`, or `delegate:<function>` |
| F7 | model: string |
| F8 | tokens: object — `input`, `output`, `cache_read`, `cache_write`, `requests` (and `subagent_requests` from `record`) |
| F9 | usd: number — only when a price is configured |
| F10 | seconds, tokens_known — on delegation records |
| F11 | agent: string — the agent type that spent the tokens, `main` for the session itself; absent in records written before version 0.3.0 and on delegation records |
| I1 | Each line of the costs file MUST be one JSON object; lines are only appended. |

## Decisions

#### ADR-PLUG-1 — One repository for three plugins; build output only in release/

**Context.** SpecItOut and VibeItOut share most of their clients, guard and policies, and all three bundle the
same Python runtime. Copying shared files into each plugin folder produced duplicate policies.

**Decision.** Sources once; build output only in `release/`, which is also the marketplace.

**Consequences.** A change is tested against the staged plugin, never the source folder; `release/` must be
rebuilt before a change can be tried in a session.

| | Statement |
|---|---|
| D1 | The three plugins and their shared runtime live in one repository holding sources only; every combined or generated file exists only in the git-ignored `release/`. |
| O1 | rejected: one repository per plugin — they change together, and the shared files would be copied between repositories. |
| O2 | rejected: copying shared files and generated output into each plugin's folder — duplicate copies drifted apart. |
| C1 | A plugin source folder is not runnable; development uses `release/<plugin>/current`. |
| C2 | A file in both a plugin folder and `shared/` fails the build (R-PLUG-002.C4). |

---

#### ADR-PLUG-2 — Standard library only

**Context.** The plugins run inside whatever Python a developer's host provides, on several hosts.

**Decision.** Standard library only, stated in every module's docstring.

**Consequences.** Parsing (front matter, JSONL transcripts, harness output) is written by hand.

| | Statement |
|---|---|
| D1 | The build, the launchers, the policy guard, the delegation runner, the cost recorder, the OpenCode installer and the bundled runtime use only the Python standard library and POSIX shell. |
| O1 | rejected: third-party packages — each is a lasting liability (policy `dependencies`) and would need installing into every host's Python. |
| C1 | The plugins run with any `python3` on the machine, without a virtual environment. |
| C2 | SpecItOut's OpenCode adapter (`server.ts`) is TypeScript only because OpenCode loads plugins in that form. |

---

#### ADR-PLUG-3 — No MCP: command-line clients and hooks

**Context.** The earlier specification (SRC-17) had five requirements R-MCP-001 to R-MCP-005 that allowed MCP
servers for resources, tools and prompts but never for skills, agents or hooks, and required every capability
to be reachable from the CLIs.

**Decision.** No MCP at all. What replaced it: the plugin delivers skills, agents and hooks, and the
command-line clients are the only front door to each store.

**Consequences.** R-MCP-001 to R-MCP-005 are superseded by this decision, not migrated as requirements.

| | Statement |
|---|---|
| D1 | The plugins register no MCP server: skills, agents and hooks reach a session through the Claude Code plugin, and every operation an agent performs is a command-line call (`sio`/`vio`, `sio-docs`, `sio-policy`, `sio-delegate`, `sio-cost`, `sio-vault`/`vg`). |
| O1 | rejected: an MCP server for the vault, the issues or the specification — a second route to the same stores, which a subagent may not have. |
| O2 | rejected: an app-hosted MCP server — a session's behaviour would depend on the app running. |
| C1 | The VibeItOut build step excludes anything named `mcp` from its runtime bundle (R-PLUG-009.C1). |
| C2 | Every capability is scriptable and testable without a session. |

---

#### ADR-PLUG-4 — Shared sources name SpecItOut's commands; VibeItOut's are renamed at build

**Context.** VibeItOut is built from SpecItOut's sources but must be distinguishable from it in a session.

**Decision.** Rename at build, by a pattern that touches only whole command names.

**Consequences.** The runtime module stays `sio` in both; VibeItOut's build step also renames the quoted
commands in the bundled runtime's messages (R-PLUG-009.C2).

| | Statement |
|---|---|
| D1 | shared/ names SpecItOut's commands (`sio`, `sio-docs`, `sio-policy`, `sio-cost`, `sio-delegate`); VibeItOut's release renames them to `vio…` while it is staged. |
| O1 | rejected: the same command names in both plugins — the two plugins' commands could not be told apart on one PATH or in one session. |
| O2 | rejected: a second copy of shared/ with VibeItOut's names — two homes for each file. |
| C1 | shared/ files must name the commands in a form the renaming recognizes (R-PLUG-003.C2, C3). |
| C2 | Templates keep `sio`, because both plugins write them into SpecItOut repositories. |
| C3 | `route.sh` lets one `~/.local/bin` name reach either plugin (R-PLUG-012). |

---

#### ADR-PLUG-5 — A released version is never rebuilt with different contents

**Context.** Installs are cached by version.

**Decision.** Immutable release folders, compared by file list, bytes and executable bits.

**Consequences.** Carries forward R-INST-005.C2 of the earlier specification (SRC-17).

| | Statement |
|---|---|
| D1 | A version folder under `release/` is immutable: the build keeps an identical one and fails on a different one. |
| O1 | rejected: overwriting a release — Claude Code caches installs by version, so the change would never reach an installed copy. |
| C1 | Every shipped change needs a version bump in `plugin.json` and the plugin's `CHANGELOG.md` (R-PLUG-006.C3). |
| C2 | Old versions accumulate in `release/` and are removed by hand. |

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.11.0 | 2026-12-28 | guard failures: protected files stay protected; VibeItOut in OpenCode (#45, #46, #47) |
| 0.7.2 | 2026-12-16 | as built (#24): the build steps share skill and agent generation, the skill check and the policy audit in build_common.py |
| 0.5.8 | 2026-12-14 | as built (#18): the plugin build steps share shared/scripts/build_common.py; the one front-matter difference is a parameter |
| 0.3.0 | 2026-12-14 | Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19) |
| 0.2.0 | 2026-11-29 | Page created |
| 0.7.2 | 2026-12-16 | as built (#24): the build steps share skill and agent generation, the skill check and the policy audit in build_common.py |
| 0.5.8 | 2026-12-14 | as built (#18): the plugin build steps share shared/scripts/build_common.py; the one front-matter difference is a parameter |
| 0.3.0 | 2026-12-14 | Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19) |
| 0.2.0 | 2026-11-29 | Page created |
