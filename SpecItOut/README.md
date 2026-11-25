# SpecItOut plugin

The SpecItOut lifecycle as one self-contained plugin for Claude Code (with adapters for Qwen Code and
OpenCode): six command-line clients, 29 skills, 25 agents, four hooks, 31 policy topics loaded on demand,
and bootstrap templates for implementation projects. Full documentation: `../../Proposals/SpecItOut-Plugin.pdf`.
Process: `../../Proposals/SpecItOut-Docs-Formats.pdf`, `../../Proposals/SpecItOut-End-to-End-Process.pdf`,
`../../Proposals/SpecItOut-Implementation-Projects.pdf`; clients: `../../Proposals/SpecItOut-CLI-Clients.pdf`.

## What it costs a session

Measured live (Claude Code 2.1.325, `/context`): the plugin adds about **3.4k tokens** at session start —
skill descriptions about 1.5k, agent descriptions about 1.9k, plus two SessionStart lines. Policy text is
loaded only when a step needs it (about 420 tokens a topic), once per context. Target: under 20k.

## Layout

```
.claude-plugin/   plugin.json (disabled by default), marketplace.json, icon.svg, build-stamp.json
bin/              sio · sio-vault · sio-docs · sio-policy · sio-delegate · sio-cost   (on the PATH while enabled)
lib/              sio_docs.py; specitout/ (the vault and issue clients, bundled by the build)
skills/           29 skills, generated from src/skills.py           — never edit by hand
agents/           25 agents, generated from src/agents/             — never edit by hand
hooks/            hooks.json: SessionStart, PreToolUse, PostToolUse, Stop → scripts/policy.py
policies/         31 topics + registry.json (what each governs; which guard rule loads it)
scripts/          lifecycle.py (sio init|change|handoff|reconcile|context|source|env), stages.py (sio items|correct|
                  release|coverage|plan|config), templates.py (sio templates),
                  policy.py (guard, hooks, sio-policy), delegate.py (sio-delegate), cost.py (sio-cost),
                  build_plugin.py, check_setup.sh, publish_pages.sh
templates/        Tier A skeletons; docs.*.json; the global context block; implementation/ (28 project templates, common/, docs-site/)
hosts/            claude-code/, qwen/ (settings fallback), opencode/ (plugin + config)
src/              skills.py; agents/registry.json, agents/bodies/ · agents/shared/ from ../shared
shared.json       the files copied from ../shared (launchers, clients, guard, hooks, templates, shared policies) with
                  their hashes — edit those in ../shared, never here
tests/            test_policy_guard.py (29 cases), test_stages.py (the stage commands on copies of the examples)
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
| Design (MockItOut drafts) | `sdd-design` | design-author, ux-reviewer, verdict-drafter | `sio change drafts · start · record` | design-objects, change-control |
| Architect (ArchItOut drafts) | `sdd-architect` | architecture-author/-reviewer | `sio change …`, `sio-docs promote · suspects` | architecture |
| Specify · release · hand-off | `sdd-specify`, `sdd-revise`, `sdd-apply`, `sdd-handoff`, `sdd-build` | spec-author/-reviewer/-reader | `sio change apply`, `sio handoff` | spec-format, versioning |
| Implement · plan · review | `sdd-decompose`, `sdd-implement`, `sdd-verify`, `sdd-review`, `sdd-review-issues` | implementer, challenger, queue-analyst, review-packer, issue-reviewer | `sio plan`, `sio issues queue · enqueue`, `sio-docs ledger` | test-first, issues-client, conventions |
| Test · accept | `sdd-test-plan` | test-planner, tester | `sio items add · result · status · accept` | test-first |
| Correct | `sdd-correct` | issue-reviewer | `sio correct file · status` | lifecycle |
| Deliver | `sdd-deliver`, `publish-pages` | release-scribe | `sio release check · record`, `publish_pages.sh` | release, review-policy |
| Reconcile · forge sync | `sdd-reconcile`, `sdd-issue-sync` | issue-sync-resolver | `sio reconcile`, `sio issues sync` | versioning, issues-client |
| Trace · coverage · cost | `sdd-trace` | spec-reader | `sio coverage`, `sio-cost report` | conventions, delegation |
| Capture | `sdd-capture`, `vault-*` | vault-scribe/-librarian/-curator | `sio-vault` | vault-capture, vault-retrieval |

Prototypes: the VibeItOut plugin; `sdd-prototype` serves prototype projects already under SpecItOut.

## Install and enable (Claude Code)

```bash
claude plugin marketplace add <path>/SpecItOut-Plugins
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
python3 scripts/build_plugin.py --runtime ../runtime   # bundle the clients; regenerate skills and agents
python3 scripts/build_plugin.py --check-only                        # CI: nothing stale, audit clean
python3 tests/test_policy_guard.py                                  # the guard
claude plugin validate . --strict                                   # Claude Code's own checks
```

The build refuses contents that changed under an unchanged version. In development without a bundled
runtime, set `SPECITOUT_SRC=../runtime`.

## Verified

- `claude plugin validate --strict`: passes. Loaded live in Claude Code: skills and agents appear, and the
  PreToolUse guard refused `sio-vault search` until `vault-retrieval` was loaded.
- `sio init --impl-kind …` with the swift-library, dotnet-library, macos-swiftui-app, python-cli,
  python-service and generic templates: each builds and its tests pass (libraries: unit and reference-app
  integration suites). Electron, Qt, GTK, WPF and Positron templates are not built here (toolchain or OS).
- `sio-cost` on a real session transcript; `sio-docs ledger` on `../Implementation`.
