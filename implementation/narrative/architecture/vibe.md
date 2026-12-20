---
title: "VibeItOut prototyping"
impl_version: 0.1.0
status: draft
updated: 2026-12-15
page_id: IMPL.VIBE
---

# VibeItOut prototyping

Realizes **A-VIBE-1** – **A-VIBE-5**, stores **M-VIBE-1** – **M-VIBE-3**; requirements R-VIBE-001 – R-VIBE-024.

## Modules

| Path | Responsibility |
|---|---|
| `VibeItOut/bin/vio` | Shell dispatcher (A-VIBE-2, R-VIBE-022): `run`, `commit`, `health`, `graduate`, `init --layout prototype` → `scripts/vibe.py`; other `init`, `env`, `context`, `change`, `handoff`, `reconcile`, `source` → `scripts/lifecycle.py`; `templates` → `scripts/templates.py`; anything else → `scripts/issues.py` (the issue client). |
| `VibeItOut/scripts/vibe.py` | The entry point (A-VIBE-1): run control, `vio commit`, both hook handlers, the parser and `main`; it imports the command modules below. Standard library only; shells out to git, `lib/sio_docs.py` and `bin/vio issues …`. `bin/vio` and the hooks call only this file. |
| `VibeItOut/scripts/vibe_common.py` | The plumbing the others share (A-VIBE-1): `Refusal`, `Usage`, `emit`, `run`, `git`, `ident`, `docs_tool`, `client`, `Proto`, `find_proto`, `dirty`, `source_record`, `HEALTH_DEFAULTS` and the path and tier constants. Imports no sibling, so there is no cycle. |
| `VibeItOut/scripts/vibe_init.py` | `vio init --layout prototype` with its templates (A-VIBE-1); `--mockup-pack` names the design tier's pack in its `docs.json` entry (R-LIFE-029). |
| `VibeItOut/scripts/vibe_health.py` | `vio health`, the code signals and `since_audit` (A-VIBE-1); `mockup_signals` reads `vio-docs mockups` for the design tier's `mockups` and `screens_without_mockup` and the amber advice (R-VIBE-025). |
| `VibeItOut/scripts/vibe_graduate.py` | `vio graduate`: readiness, freeze and `--to` (A-VIBE-1). Imports `cmd_health` from `vibe_health`. |
| `VibeItOut/hooks/vibe-hooks.json` | SessionStart and PreToolUse registrations (A-VIBE-3), referenced from `.claude-plugin/plugin.json`. |
| `VibeItOut/src/skills.py` | The eight skill texts and `X`, the extra front matter per skill (`vibe-status` is forked: `context`, `model`, `effort`); `render()` gives each `SKILL.md`, `main()` writes it (A-VIBE-4). `vibe-audit` files one audit issue, gives its number to the auditors and closes it; `code-auditor` runs alongside, the four that commit run one after another (definition, design, specification, site) because they share the docs worktree and `vio commit` builds and checks all of it (R-VIBE-024.C12). |
| `VibeItOut/src/agents/` | `registry.json` (name, model, effort, `autoCompactWindow` when given, tools, policies, never-list) and `bodies/<name>.md`; compiled into `agents/<name>.md` by `scripts/build_vibeitout.py`. |
| `VibeItOut/policies/` | `vibe-flow.md`, `vibe-queue.md`, `vibe-audit.md`, `graduation.md` and `registry.json` with their guard triggers (A-VIBE-5). `vibe-flow` requires a mockup or exemption per screen a prompt adds or changes and the `mockups_missing` retry; `vibe-audit` holds the design completeness test and the Backfilling mockups procedure of `design-auditor` (R-VIBE-026). |

## Key functions

The module is named in each row's first cell; `vibe_common` is imported by all the others, `vibe_health` by `vibe.py` and `vibe_graduate`.

| Symbol | Role |
|---|---|
| `vibe_common`: `Proto`, `find_proto` | The prototype: manifest (M-VIBE-2), docs worktree, run state (M-VIBE-1), item tiers, health config. Found from the current folder upward, or from another worktree through `git rev-parse --git-common-dir` (R-VIBE-023.C5). |
| `vibe_common`: `Refusal`, `Usage`, `emit`; `vibe`: `main` | One JSON document per call; refusal → exit 1, usage → exit 2 (R-VIBE-023). |
| `vibe_common`: `run`, `git`, `ident`, `docs_tool`, `client`, `dirty` | Subprocess helpers: git with a fallback identity (R-VIBE-002.C7), `vio-docs`, and the issue client parsed as JSON. |
| `vibe_init`: `cmd_init`, `ns_impl`, `tier_template`, `vio_text`, `docs_config`, `site_yml`, `merged_settings`, `on_github`; `vibe_common`: `source_record` | Initialization and adoption (R-VIBE-001 – R-VIBE-006). `vio_text` rewrites `sio…` command names in shared templates to `vio…`. |
| `vibe`: `cmd_run`, `run_next`, `dispatch`, `deps_done`, `queue_summary` | Run control (R-VIBE-007 – R-VIBE-009). `play --allow-red` records `allow_red` in the run state (dropped when a new run id starts); `run_next` passes over ready features (type `feature`, no `refactor` label) while `code_signals` is red, computing it lazily and without the tests, and answers `held_by_health`, `signals` and `override` when only those are ready (R-VIBE-008.C9 – C11). |
| `vibe`: `cmd_commit`, `selected`, `stage`, `commit_lock`, `rel_to`, `issue_refs`, `NEVER_STAGED`, `DOC_PATH` | Linked commits (R-VIBE-010 – R-VIBE-013). |
| `vibe_health`: `code_signals`, `cmd_health`, `commits`, `since_audit`, `text_lines`, `duplicates`, `is_import_line`, `RANK`, `CODE_EXT`, `TEST_RE`; `vibe_common`: `HEALTH_DEFAULTS` | Health (R-VIBE-014 – R-VIBE-016). `code_signals` holds the code signals of R-VIBE-014 and their status (`code_status`); `cmd_health` adds the process and document signals, `audit_due` (R-VIBE-015.C9) and the `code_status` of `--mark-audit`. `duplicates` hashes runs of `dup_window` meaningful lines and skips one-line import statements (`is_import_line`, R-VIBE-014.C12); `code_signals` leaves source files matching a `dup_exclude` glob (`fnmatch` on the path, as `large_file_limits`) out of that call only (C10, C11). |
| `vibe_graduate`: `cmd_graduate`, `readiness`, `freeze_tags`, `tag_exists` | Graduation (R-VIBE-017 – R-VIBE-019). |
| `vibe`: `hook` | `session-start` line and `pre-tool` guard (R-VIBE-020, R-VIBE-021). |

## Data flow: one issue

```mermaid
sequenceDiagram
  participant R as vibe-run
  participant V as vio (scripts/vibe.py)
  participant I as issue client
  participant P as prototype-implementer
  participant G as git (main + docs)
  R->>V: vio run play
  V->>I: issues dispatch --run
  R->>V: vio run next
  V->>I: issues queue / show (dependencies)
  V-->>R: issue n
  R->>P: issue n, run id
  P->>V: vio commit n --code … --docs …
  V->>G: lock, vio-docs build + check
  V->>G: docs commit (Issue, Spec-Ref)
  V->>G: code commit (Issue, Docs, Spec-Ref)
  P->>I: issues finish / close
```

`cmd_commit` selects each side on its own: `--code` and `--docs` default to every changed file of their worktree only
when neither is given. With only one named, the other side's selection is empty (nothing from it is committed, its
changes go to `left_uncommitted`), and `--code` alone without `--no-doc-change` is refused with a message naming
`--docs` (R-VIBE-010 C5, R-VIBE-012 C6; test `test_06c`).

## Configuration

- `.specitout/sdd.json` on main (M-VIBE-2): `docs.worktree` and `docs.branch` locate the documents;
  `docs.tiers` decides whether a design tier exists; `health.thresholds` (`"defaults"` or an object) and
  top-level `health` keys override `HEALTH_DEFAULTS`; `implementation.test` is the command
  `vio health --run-tests` and `vio graduate --check --run-tests` run.
- Environment: `SPECITOUT_ACTOR` (the dispatch actor, default `agent:vibe-run`); `SPECITOUT_PYTHON` (the
  interpreter `bin/_py.sh` picks).

## Files written

| File | By | When |
|---|---|---|
| `.specitout/sdd.json`, `CLAUDE.md`, `.claude/settings.json`, `.gitignore` (main) | `cmd_init` | `--apply` |
| tier templates, `site.yml`, `.specitout/docs.json`, `.gitignore`, `.github/workflows/pages.yml`, `definition/sources/SRC-1.md` (docs worktree) | `cmd_init` | `--apply` |
| `.specitout/run.json` (untracked) | `cmd_run`, `cmd_health --mark-audit`, `cmd_graduate --freeze` | each state change |
| `<git common dir>/vibeitout-commit.lock` | `commit_lock` | during `vio commit` |
| tags `proto-v<def>`, `-docs`, `-issues` | `cmd_graduate --freeze --apply` | once |
| new repositories' `sdd.json` (`references`, `graduated_from`, `review`), `.claude/settings.json`, `definition/sources/SRC-1…4.md` | `cmd_graduate --to --apply` | once |

## Error handling

Every check that can refuse runs before the first write or commit; a refused call prints
`{"error": …}` and exits 1. argparse errors go through `Parser.error` to exit 2. A copied script's
`SystemExit("message")` (from `lifecycle.impl_plan`) becomes a refusal. The hooks catch every exception,
print it to standard error and exit 0.

## Tests

`VibeItOut/tests/test_vibe.py` runs the commands end to end in a scratch directory with `HOME` redirected:
`VibeFlow` (init → issues → run control → commit → health → graduation), `DesignTier` (a prototype with a
design tier, the guard, design coverage, SRC-4) and `AdoptExisting` (`--existing`). It needs git 2.42 or
later (`git worktree add --orphan`); the steps needing the bundled issue client are skipped when it does not
run. `VibeItOut/scripts/build_vibeitout.py` checks the generated skills and agents and smoke-tests `bin/`.

## Known debt

- `vio graduate --freeze` tags the branch named `main`; an adopted repository whose code branch has another
  name (as `AdoptExisting` uses, `trunk`) has no `main` to tag.
- `vio init --apply` does not roll back: a failure after the first commit (for example a failing
  `vio-docs build`) leaves a partly initialized repository.
- `suspects_amber` is in `HEALTH_DEFAULTS` but unused: any suspect is amber.
- `vio run next` appends to `history` without the 20-entry trim that play, pause and stop apply.
- The worktree guard denies hand edits to the docs worktree's `requirements.txt` and `.github/workflows/`,
  which only `vio init` and `vio-docs build` then write.
- No automated tests yet for the commit lock, the session-start line, `vio run next`'s no-issue
  reasons other than `held_by_health`, or the freeze refusals.
- `code_signals` was split out of `cmd_health` so that `run_next` can use it.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
| 0.0.7 | 2026-12-14 | `code_signals`, `audit_due`, `code_status`, `held_by_health` and `play --allow-red` described (#9) |
| 0.0.8 | 2026-12-14 | Audit order and the one audit issue described (#11) |
| 0.0.9 | 2026-12-14 | `vibe.py` split into `vibe_common`, `vibe_init`, `vibe_health`, `vibe_graduate` (#13) |
| 0.0.10 | 2026-12-15 | `dup_exclude` and import lines left out of the duplicate count described (#21) |
| 0.0.11 | 2026-12-20 | Design steps of the policies, skills and agents: a mockup or exemption per screen, the backfill by `design-auditor` (#33) |
