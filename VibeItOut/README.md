# VibeItOut plugin

The prototype phase of AI-driven development as a Claude Code plugin (proposal P71,
`../Proposals/SpecItOut-VibeItOut.pdf`). The developer prompts. Agents define, design, specify and queue
the work, then build it one issue at a time. The definition, the design (P79, when the product has a UI),
the specification and the implementation site are written **as the code is**, on a `docs` worktree beside the project. When the prototype has shown what the
product is, **graduation** creates SpecItOut repositories for a production rebuild.

VibeItOut is separate from the SpecItOut plugin and installs without it. A prototype project enables
`vibeitout`. The projects that graduation creates enable `specitout`.

## What it costs a session

Measured live with Claude Code `/context` (model haiku, the plugin enabled through `--plugin-dir`):
skill descriptions **~610 tokens** (9 skills) and agent descriptions **~594 tokens** (7 agents; measured before `design-auditor` was added), so about
**1.2k** in all. A prototype project adds two SessionStart lines. Policy text loads only when a step needs it.

## Layout

```
The released plugin (release/vibeitout/<version>/): OWN files from this folder, shared ones from ../shared, built
ones produced by ../build.py.

.claude-plugin/   plugin.json (defaultEnabled: false), icon.svg
bin/vio           OWN dispatcher: run|commit|health|graduate and init --layout prototype → scripts/vibe.py;
                  other lifecycle verbs → scripts/lifecycle.py; templates; everything else → scripts/issues.py
bin/vio-*         shared (bin/sio-* renamed by the build): vio-docs, vio-policy, vio-delegate, vio-cost, _py.sh
lib/              shared: sio_docs.py · built: specitout/ (issue and vault clients, from ../runtime)
scripts/          OWN: vibe.py (run, commit, hooks, parser), vibe_init.py, vibe_health.py, vibe_graduate.py,
                  vibe_common.py (shared plumbing), issues.py (the issue-client shim); build_vibeitout.py (source only)
                  shared: lifecycle.py, templates.py, policy.py, cost.py, delegate.py
hooks/            hooks.json (shared: the policy guard) · vibe-hooks.json (OWN: session line, worktree guard)
policies/         OWN: vibe-flow, vibe-queue, vibe-audit, graduation · shared: the common topics + impl-*
                  registry.json: built from this folder's own topics + ../shared (origin: vibeitout | shared; `extend`
                  adds VibeItOut's guard paths to a shared topic)
skills/ agents/   built from src/; the vault skills and agents are SIO-Vault's
src/              OWN: skills.py, agents/registry.json, agents/bodies/ · shared: agents/shared/
templates/        shared: Tier A skeletons, docs.*.json, implementation templates
tests/            test_vibe.py (source only, run by ../build.py against the staged plugin)
```

## Commands (scripts/vibe.py)

| Command | What it does |
|---|---|
| `vio init --name N --layout prototype --dir D [--impl-kind …] [--description …] [--apply]` | Creates one repository: code on `main` (implementation template), an orphan `docs` branch at `../N.docs` with `definition/`, `design/` (unless `--design no`, or a library, cli or service kind), `specification/`, `implementation/` and one `site.yml`, and an orphan `issues` branch. Also writes `sdd.json` (`kind: prototype`), `CLAUDE.md` and `.claude/settings.json`. Dry run unless `--apply`. `--existing` adopts the clean repository at `--dir` instead: its files are kept, `CLAUDE.md` is appended to and settings merged, and the docs worktree goes at `../<folder>.docs`. On GitHub the docs branch gets a Zensical Pages workflow. |
| `vio run play [--allow-red]\|pause\|stop\|status\|next` | Run control in the untracked `.specitout/run.json`. `next` hands planned entries to the run and names the next issue whose dependencies are done; while code health is red it holds back features (`held_by_health`) unless the developer played with `--allow-red`. |
| `vio commit ISSUE --summary S [--no-doc-change R] [--refactor]` | Commits the docs worktree first, then the code with `Issue:`, `Docs:` and `Spec-Ref:` trailers. Refuses a failing `vio-docs check` and code without documents. One lock covers both worktrees. |
| `vio health [--run-tests] [--mark-audit]` | Language-neutral decay signals: churn, large files, duplicated blocks (import lines and `dup_exclude` files not counted), TODOs, test ratio, suspects, unstable items. Returns `status` (green, amber or red), `code_status` (code signals alone), `audit_due` and advice. |
| `vio graduate --check \| --freeze [--known-gap T …] [--apply] \| --to D --name N --layout federated\|consolidated\|standalone [--apply]` | `--check` reports readiness. `--freeze` tags `proto-v<def>` (main), `proto-v<def>-docs` (docs) and `proto-v<def>-issues`, and records a health snapshot and the accepted known gaps. `--to` runs SpecItOut's init, records reference `Proto` and `graduated_from` (tags, health, known gaps), sets the `fast-track` preset, and writes SRC-1..3, plus SRC-4 for the design. |

## Install and enable

```bash
claude plugin marketplace add <path>/SpecItOut-Plugins/release     # after ../build.sh
claude plugin install vibeitout@specitout-plugins
cd <prototype> && claude plugin enable vibeitout@specitout-plugins --scope project   # vio init writes this setting
```

## Build and check

```bash
cd .. && ./build.sh      # stages the plugin with ../shared, runs scripts/build_vibeitout.py and tests/ there,
                         # validates, and releases it to release/vibeitout/<version>/
```

This folder holds only VibeItOut's own sources; shared files live in `../shared` and are added only in the
release. The build refuses to overwrite a released version with different contents: bump `plugin.json`.

## Known gaps

- The shared issue client accepts only `kind: specification|implementation`. `scripts/issues.py` presents a
  prototype to it as an implementation project. The client also has no `refactor` type (a `refactor` label
  is used instead), and an agent cannot reach `implemented`/`verified` without an `implemented-by` link at
  creation. So in a prototype, "done" means a finished entry, a closed issue and the commit trailers.
- The copied `vio context` reads `spec-refs`, but the client returns `spec_refs`, so cited items are not
  bundled. The fix belongs in SpecItOut's lifecycle.py.
- The ledger lives at `implementation/ledger/`, outside the built site, because `vio-docs check` requires
  every generated page to be in the navigation.
- The frozen state is kept in the untracked `run.json`. A fresh clone sees only the tags.
- The app (P71 section 14) is not part of this plugin. The analysis after graduation is SpecItOut's
  (`sdd-adopt-prototype`, `prototype-analyst`, `sio proto`).
