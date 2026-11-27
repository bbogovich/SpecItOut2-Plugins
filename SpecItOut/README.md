# SpecItOut plugin

The SpecItOut lifecycle as one self-contained plugin for Claude Code (with adapters for Qwen Code and
OpenCode): six command-line clients, 32 skills, 27 agents, four hooks, 32 policy topics loaded on demand,
and bootstrap templates for implementation projects. Full documentation: `../../Proposals/SpecItOut-Plugin.pdf`.
Process: `../../Proposals/SpecItOut-Docs-Formats.pdf`, `../../Proposals/SpecItOut-End-to-End-Process.pdf`,
`../../Proposals/SpecItOut-Implementation-Projects.pdf`; clients: `../../Proposals/SpecItOut-CLI-Clients.pdf`.

## What it costs a session

Measured live (Claude Code 2.1.325, `/context`): the plugin adds about **3.4k tokens** at session start —
skill descriptions about 1.5k, agent descriptions about 1.9k, plus two SessionStart lines. Policy text is
loaded only when a step needs it (about 420 tokens a topic), once per context. Target: under 20k.

## Layout

```
The released plugin (release/specitout/<version>/). Marked (shared) comes from ../shared; (built) is produced by
the build; everything else is this folder's own source.

.claude-plugin/   plugin.json (disabled by default), icon.svg
bin/              sio · sio-cost · sio-delegate · sio-opencode (own) · sio-docs · sio-policy · _py.sh (shared)
                  (on the PATH while enabled)
lib/              sio_docs.py (shared); specitout/ (built: the vault and issue clients from ../runtime)
skills/           28 skills (built from src/skills.py)
agents/           24 agents (built from src/agents/)
hooks/            hooks.json (shared): SessionStart, PreToolUse, PostToolUse, Stop → scripts/policy.py
policies/         own topics (lifecycle, release, review, setup, …) + the shared ones; registry.json
                  (built: own topics merged with ../shared/policies/registry.json)
scripts/          lifecycle.py (sio init|change|handoff|reconcile|context|source|env), stages.py (sio items|correct|
                  release|coverage|plan|config), templates.py (sio templates), promote.py (sio proto),
                  policy.py (guard, hooks, sio-policy), delegate.py (sio-delegate), cost.py (sio-cost)
                  (those five shared), check_setup.sh, route.sh, publish_pages.sh; build_plugin.py (source only)
templates/        (shared) Tier A skeletons; docs.*.json; the global context block; implementation/ (28 project templates, common/, docs-site/)
hosts/            claude-code/, qwen/ (settings fallback), opencode/ (plugin + config)
src/              skills.py; agents/registry.json, agents/bodies/ · agents/shared/ (shared)
tests/            test_policy_guard.py (29 cases), test_stages.py (the stage commands on copies of the examples), …
                  (source only, run by ../build.py against the staged plugin)
```

## Commands

| Command | What it is |
|---|---|
| `sio` | Issues and the queue (bundled client) plus `init`, `templates`, `change`, `handoff`, `reconcile`, `context`, `source`, `env`; the stage steps `items` (Test), `correct` (Correct), `release` (Deliver), `coverage`, `plan`, `config` |
| `sio-vault` | The vault knowledge graph |
| `sio-docs` | Definitions and specifications (Tier A), the compiled site, `order`, and the implementation `ledger` |
| `sio-policy` | Policies on demand and the guard (`need`, `show`, `list`, `audit`, `guard`, `record`, `start`, `hook`) |
| `sio-delegate` | Send a self-contained task to another harness or model (`delegation` in `~/.claude/specitout.json`) |
| `sio-cost` | Token cost per task, issue and requirement, read from the session transcript |

## Lifecycle coverage

| Stage or activity | Skill | Agents | Scripts | Policies |
|---|---|---|---|---|
| Setup | `specitout-setup` | — | `check_setup.sh`, `sio config` | setup, delegation |
| Initialize | `sdd-init` | project-initializer | `sio init`, `sio templates` | lifecycle, impl-common, docs-sites |
| Define · ingest · spikes | `sdd-define`, `sdd-research` | definition-author/-reviewer, ingest-analyst, researcher | `sio source add · ingest`, `sio change` | definition, change-control |
| Adopt a graduated prototype | `sdd-adopt-prototype` | prototype-analyst | `sio proto status · evidence · coverage` | adoption, review-policy |
| Ingest (definition and design) | `sdd-ingest` | ingest-analyst | `sio source ingest [--tier design] [--convert]`, `sio-docs locate` | definition, design-format |
| Design (design tier, MockItOut drafts) | `sdd-design`, `sdd-design-triage` | ux-designer, ux-reviewer, design-triager, verdict-drafter | `sio change drafts · start · record`, `sio-docs coverage --tier design · suspects · repin · locate` | design-format, change-control |
| Architect (ArchItOut drafts) | `sdd-architect` | architecture-author/-reviewer | `sio change …`, `sio-docs promote · suspects` | architecture |
| Specify · release · hand-off | `sdd-specify`, `sdd-revise`, `sdd-apply`, `sdd-handoff`, `sdd-build` | spec-author/-reviewer/-reader | `sio change apply`, `sio handoff` | spec-format, versioning |
| Implement · plan · review | `sdd-decompose`, `sdd-implement`, `sdd-verify`, `sdd-review`, `sdd-review-issues` | implementer, challenger, queue-analyst, review-packer, issue-reviewer | `sio plan`, `sio issues queue · enqueue`, `sio-docs ledger` | test-first, issues-client, conventions |
| Test · accept | `sdd-test-plan` | test-planner, tester | `sio items add · result · status · accept` | test-first |
| Correct | `sdd-correct` | issue-reviewer | `sio correct file · status` | lifecycle |
| Deliver | `sdd-deliver`, `publish-pages` | release-scribe | `sio release check · record`, `publish_pages.sh` | release, review-policy |
| Reconcile · forge sync | `sdd-reconcile`, `sdd-issue-sync` | issue-sync-resolver | `sio reconcile`, `sio issues sync` | versioning, issues-client |
| Trace · coverage · cost | `sdd-trace` | spec-reader | `sio coverage`, `sio-cost report` | conventions, delegation |
| Capture | `sdd-capture`, `vault-*` | vault-scribe/-librarian/-curator | `sio-vault` | vault-capture, vault-retrieval |

Prototypes: the VibeItOut plugin. A graduated prototype becomes a SpecItOut project (`vibe-graduate`), rebuilt under the `fast-track` preset: `sdd-adopt-prototype` analyses the frozen prototype (`sio proto`) and every production item cites its origin as `Proto:ID@version`.

## Install and enable (Claude Code)

```bash
claude plugin marketplace add <path>/SpecItOut-Plugins/release     # after ../build.sh
claude plugin install specitout@specitout-plugins
cd <project> && claude plugin enable specitout@specitout-plugins --scope project
<plugin>/scripts/check_setup.sh --repair --host claude
```

The plugin is `defaultEnabled: false`: it loads only where a project enables it. `--plugin-dir` alone does
not enable it either. Qwen Code: `qwen extensions install` converts it, or merge `hosts/qwen/settings.json`;
OpenCode 2.x: `sio-opencode --project <dir>` links the `hosts/opencode/specitout/` adapter into the project's
`.opencode/plugins/`, converts the agents into `.opencode/agents/` and adds `skills/` to its `opencode.json`
(`--check`, `--uninstall`). `check_setup.sh --host qwen|opencode`.

## Build and check

```bash
cd .. && ./build.sh      # stages the plugin with ../shared, runs scripts/build_plugin.py and tests/ there,
                         # validates, and releases it to release/specitout/<version>/
```

This folder is not a runnable plugin on its own (the shared files, the runtime and the generated skills and
agents are added only in the release); run commands from `release/specitout/current`. The build refuses to
overwrite a released version with different contents: bump `plugin.json`.

## Verified

- `claude plugin validate --strict`: passes. Loaded live in Claude Code: skills and agents appear, and the
  PreToolUse guard refused `sio-vault search` until `vault-retrieval` was loaded.
- `sio init --impl-kind …` with the swift-library, dotnet-library, macos-swiftui-app, python-cli,
  python-service and generic templates: each builds and its tests pass (libraries: unit and reference-app
  integration suites). Electron, Qt, GTK, WPF and Positron templates are not built here (toolchain or OS).
- `sio-cost` on a real session transcript; `sio-docs ledger` on `../Implementation`.
