# VibeItOut plugin

The prototype phase of AI-driven development as a Claude Code plugin (proposal P71,
`../Proposals/SpecItOut-VibeItOut.pdf`). The developer prompts. Agents define, specify and queue the work,
then build it one issue at a time. The definition, the specification and the implementation site are
written **as the code is**, on a `docs` worktree beside the project. When the prototype has shown what the
product is, **graduation** creates SpecItOut repositories for a production rebuild.

VibeItOut is separate from the SpecItOut plugin and installs without it. A prototype project enables
`vibeitout`. The projects that graduation creates enable `specitout`.

## What it costs a session

Measured live with Claude Code `/context` (model haiku, the plugin enabled through `--plugin-dir`):
skill descriptions **~610 tokens** (9 skills) and agent descriptions **~594 tokens** (7 agents), so about
**1.2k** in all. A prototype project adds two SessionStart lines. Policy text loads only when a step needs it.

## Layout

```
.claude-plugin/   plugin.json (defaultEnabled: false), marketplace.json (specitout-plugins, at the repository root), icon.svg, build-stamp.json
bin/sio           OWN dispatcher: run|commit|health|graduate and init --layout prototype → scripts/vibe.py;
                  other lifecycle verbs → scripts/lifecycle.py; templates; everything else → scripts/issues.py
bin/sio-*         shared: sio-docs, sio-policy, sio-delegate, sio-cost, _py.sh
lib/              shared: sio_docs.py · specitout/ (issue and vault clients, bundled from ../runtime by the build)
scripts/          OWN: vibe.py, issues.py (the issue-client shim), build_vibeitout.py
                  shared: lifecycle.py, templates.py, policy.py, cost.py, delegate.py
hooks/            hooks.json (shared: the policy guard) · vibe-hooks.json (OWN: session line, worktree guard)
policies/         OWN: vibe-flow, vibe-queue, vibe-audit, graduation · shared: the common topics + impl-*
                  registry.json is merged by ../sync_shared.py (origin: vibeitout | shared; `extend` adds rules)
skills/ agents/   generated from src/ (never edit by hand); the vault skills and agents are SIO-Vault's
src/              OWN: skills.py, agents/registry.json, agents/bodies/ · shared: agents/shared/
templates/        shared: Tier A skeletons, docs.*.json, implementation templates
shared.json       every file copied from ../shared with its hash; anything not listed is VibeItOut's own
tests/            test_vibe.py
```

## Commands (scripts/vibe.py)

| Command | What it does |
|---|---|
| `sio init --name N --layout prototype --dir D [--impl-kind …] [--description …] [--apply]` | Creates one repository: code on `main` (implementation template), an orphan `docs` branch at `../N.docs` with `definition/`, `specification/`, `implementation/` and one `site.yml`, and an orphan `issues` branch. Also writes `sdd.json` (`kind: prototype`), `CLAUDE.md` and `.claude/settings.json`. Dry run unless `--apply`. |
| `sio run play\|pause\|stop\|status\|next` | Run control in the untracked `.specitout/run.json`. `next` hands planned entries to the run and names the next issue whose dependencies are done. |
| `sio commit ISSUE --summary S [--no-doc-change R] [--refactor]` | Commits the docs worktree first, then the code with `Issue:`, `Docs:` and `Spec-Ref:` trailers. Refuses a failing `sio-docs check` and code without documents. One lock covers both worktrees. |
| `sio health [--run-tests] [--mark-audit]` | Language-neutral decay signals: churn, large files, duplicated blocks, TODOs, test ratio, suspects, unstable items. Returns green, amber or red, with advice. |
| `sio graduate --check \| --freeze [--apply] \| --to D --name N --layout federated\|consolidated [--apply]` | `--check` reports readiness. `--freeze` tags `proto-v<def>` (main) and `proto-v<def>-docs` (docs). `--to` runs SpecItOut's init, records reference `Proto`, and writes SRC-1..3. |

## Install and enable

```bash
claude plugin marketplace add <path>/SpecItOut-Plugins
claude plugin install vibeitout@specitout-plugins
cd <prototype> && claude plugin enable vibeitout@specitout-plugins --scope project   # sio init writes this setting
```

## Build and check

```bash
python3 ../sync_shared.py VibeItOut                                          # copy shared/, merge the registry
python3 scripts/build_vibeitout.py [--runtime ../runtime]                      # bundle runtime, generate, check
python3 scripts/build_vibeitout.py --check-only                                # nothing stale or edited; copies current
python3 tests/test_vibe.py                                                     # init → commit → health → graduate
claude plugin validate . --strict
```

Never edit a shared file here: change it in `../shared`, then run `../build.sh`. The build refuses a copied
file whose hash has changed, and refuses changed contents under an unchanged version.

## Known gaps

- The shared issue client accepts only `kind: specification|implementation`. `scripts/issues.py` presents a
  prototype to it as an implementation project. The client also has no `refactor` type (a `refactor` label
  is used instead), and an agent cannot reach `implemented`/`verified` without an `implemented-by` link at
  creation. So in a prototype, "done" means a finished entry, a closed issue and the commit trailers.
- The copied `sio context` reads `spec-refs`, but the client returns `spec_refs`, so cited items are not
  bundled. The fix belongs in SpecItOut's lifecycle.py.
- The ledger lives at `implementation/ledger/`, outside the built site, because `sio-docs check` requires
  every generated page to be in the navigation.
- The frozen state is kept in the untracked `run.json`. A fresh clone sees only the tags.
- The app (P71 section 14) and the SpecItOut-side `prototype-analyst` / `sdd-adopt-prototype` are not part
  of this plugin.
