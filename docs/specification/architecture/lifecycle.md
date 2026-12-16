---
title: "Architecture: SpecItOut lifecycle and workflows"
spec_version: 0.7.3
status: draft
updated: 2026-12-16
page_id: ARCH.LIFE
---

# Architecture: SpecItOut lifecycle and workflows

Seven modules carry the lifecycle: the lifecycle CLI (A-LIFE-1), the template engine and catalogue (A-LIFE-2),
the stage steps (A-LIFE-3), the prototype reader (A-LIFE-4), the skill and agent sources (A-LIFE-5), host
integration and routing (A-LIFE-6) and the pages publisher (A-LIFE-7). They share one way of working: standard
library scripts printing JSON (ADR-LIFE-1), with every document change made through `sio-docs` and every issue
change through the issue client.

```mermaid
flowchart LR
  skills[Skills and agents A-LIFE-5] --> sio[bin/sio A-LIFE-6]
  sio --> life[lifecycle.py A-LIFE-1]
  sio --> stages[stages.py A-LIFE-3]
  sio --> proto[promote.py A-LIFE-4]
  sio --> tmpl[templates.py A-LIFE-2]
  life --> tmpl
  stages --> life
  proto --> life
  life --> docs[(sio-docs)]
  life --> issues[(issue client)]
  stages --> issues
```

#### A-LIFE-1 — Lifecycle CLI

The lifecycle steps more than one skill or agent performs, as one script, so every caller does them the same way
and none of it costs context to describe (ADR-LIFE-1).

**Level.** module · **Realizes.** F-LIFE-1, F-LIFE-3, F-LIFE-4, F-LIFE-5, F-LIFE-6

| | Statement |
|---|---|
| P1 | provides: `sio env`, `init`, `context`, `change start&#124;record&#124;validate&#124;apply&#124;drafts`, `handoff`, `reconcile` and `source add&#124;ingest`: `shared/scripts/lifecycle.py` is the entry point (the parser, `main` and `context`), `lifecycle_common.py` holds the shared helpers, and `lifecycle_init.py` (init), `lifecycle_change.py` (change, handoff, reconcile, the approval gate) and `lifecycle_sources.py` (source) hold the commands |
| P2 | provides: `find_project`, `env`, `docs` and `run` to the stage steps (A-LIFE-3) and the prototype reader (A-LIFE-4) |
| P3 | provides: every public name of the three modules as `lifecycle.<name>` (`lifecycle.py` star-imports each module and lists only the underscore names `_xlsx` and `_xml_paras` by hand), so the stage steps, `promote.py`, the tests and VibeItOut's init and graduation import or load `lifecycle.py` as before; the layout table `LAYOUTS`, the profile derivation tables and `impl_plan` used by init and its tests |
| U1 | uses A-LIFE-2 — template matching, rendering and merging for the implementation tier |
| U2 | uses the documents tool `sio-docs` (`lib/sio_docs.py`) — new, draft, record, release, build, check, suspects, changes, lens, show |
| U3 | uses the issue client through `bin/sio issues …` — show, create, label, close |
| D1 | data owned: M-LIFE-1 (written at init), M-LIFE-2, M-LIFE-3 |
| K1 | The lifecycle CLI MUST use the Python standard library only. |
| K2 | The lifecycle CLI MUST NOT write a tier's history files itself; drafts, records and releases MUST go through `sio-docs`. |
| K3 | Every command MUST print JSON, except `sio context`, which prints plain text. |
| K4 | `lifecycle_common.py` MUST import no sibling module and hold the helpers the other modules share (`ROOT`, `TT`, `SIO`, `TEMPLATES`, `run`, `docs`, `sio`, `find_project`, `env`, `tier_roots`, `docs_root`, `is_prototype`); `lifecycle_init`, `lifecycle_change`, `lifecycle_sources` and `lifecycle` MUST import them from it, so the modules have no import cycle (`lifecycle_change` also imports the layout tables of `lifecycle_init`), and `lifecycle.py` MUST stay the only file the launchers run. |

---

#### A-LIFE-2 — Template engine and catalogue

The bootstrap templates and the small engine that ranks and renders them.

**Level.** module · **Realizes.** F-LIFE-2

| | Statement |
|---|---|
| P1 | provides: `sio templates list&#124;show&#124;match` (`shared/scripts/templates.py`) |
| P2 | provides: `catalogue`, `context`, `fill`, `render`, `merge`, `merge_lines`, `gitignore`, `settings` and `match` to the lifecycle CLI |
| P3 | provides: the catalogue `shared/templates/implementation/<id>/` (`template.json` and `files/`), `common/` added to every project and `docs-site/` for the implementation site |
| D1 | data owned: M-LIFE-5 |
| K1 | A template MUST be data only: metadata and files with `{{placeholders}}`; adding one MUST need no code change. |
| K2 | The template engine MUST use the Python standard library only. |

---

#### A-LIFE-3 — Stage steps

The Test, Correct and Deliver stage steps, coverage, the queue plan and the global configuration.

**Level.** module · **Realizes.** F-LIFE-7, F-LIFE-8

| | Statement |
|---|---|
| P1 | provides: `sio items`, `correct`, `release`, `coverage`, `plan` and `config` (`SpecItOut/scripts/stages.py`) |
| U1 | uses A-LIFE-1 — project discovery, `env` and `sio-docs` calls |
| U2 | uses the issue client through `bin/sio issues …` — show, list, create, edit, label, comment, queue |
| U3 | uses `shared/scripts/cost.py` and `shared/scripts/delegate.py` — cost records and delegation functions |
| D1 | data owned: M-LIFE-4, M-LIFE-6 |
| K1 | A refusal MUST print `{"error": …}` and exit 1; argparse usage errors exit 2. |
| K2 | A decision (an item's result, an acceptance, a release go) MUST be recorded only for a `human:` actor. |

---

#### A-LIFE-4 — Prototype reader

Reads a graduated VibeItOut prototype from the SpecItOut project built from it (ADR-LIFE-3).

**Level.** module · **Realizes.** F-LIFE-9

| | Statement |
|---|---|
| P1 | provides: `sio proto status&#124;evidence&#124;coverage` (`SpecItOut/scripts/promote.py`) |
| U1 | uses A-LIFE-1 — project discovery and `env` |
| U2 | uses `sio_docs.parse_fm` and the issue client's front-matter reader (`specitout.issues.frontmatter`) |
| K1 | The prototype reader MUST read the prototype only through `git show` and `git ls-tree` at its tags. |
| K2 | The prototype reader MUST NOT write to the prototype repository. |

---

#### A-LIFE-5 — Skill and agent sources

The plugin's skills and agents, defined once and generated at build.

**Level.** module · **Realizes.** F-LIFE-10

| | Statement |
|---|---|
| P1 | provides: the skill sources `SpecItOut/src/skills.py` (28 skills) and the agent registry `SpecItOut/src/agents/registry.json` with the bodies in `src/agents/bodies/` (24 agents) |
| P2 | provides: the generated `skills/<name>/SKILL.md` and `agents/<name>.md`, written by `SpecItOut/scripts/build_plugin.py` |
| U1 | uses the policies in `shared/policies/` and `SpecItOut/policies/` — each skill and agent names the topics it loads |
| K1 | Generated skill and agent files MUST NOT be edited; their sources MUST be. |
| K2 | A skill MUST be at most 80 lines; procedure belongs in scripts or policies. |

---

#### A-LIFE-6 — Host integration and routing

Everything that connects the plugin to a host and to the PATH (ADR-LIFE-4).

**Level.** module · **Realizes.** F-LIFE-10

| | Statement |
|---|---|
| P1 | provides: the dispatcher `SpecItOut/bin/sio`, which sends each command to its script or to the bundled client |
| P2 | provides: `SpecItOut/scripts/route.sh`, which picks VibeItOut's or SpecItOut's launcher by project kind |
| P3 | provides: `SpecItOut/scripts/check_setup.sh`, the per-host setup check and repair |
| P4 | provides: the host files in `SpecItOut/hosts/` (Claude Code project settings, Qwen Code hooks, the OpenCode adapter) |
| U1 | uses `scripts/policy.py` — the hook commands the host files and the adapter call |
| K1 | Every `~/.local/bin` entry the setup check writes MUST be the same wrapper running `route.sh`. |
| K2 | The OpenCode adapter MUST NOT fail a session: any error MUST allow the call. |

---

#### A-LIFE-7 — Pages publisher

Builds a documentation site and pushes the HTML to the forge's pages branch.

**Level.** module · **Realizes.** F-LIFE-11

| | Statement |
|---|---|
| P1 | provides: `SpecItOut/scripts/publish_pages.sh`, run by the `publish-pages` skill |
| U1 | uses Zensical or MkDocs from the project's `.venv` or the PATH, and git |
| K1 | The pages publisher MUST NOT change the working tree or the source branch. |

## Stored entities

#### M-LIFE-1 — Project manifest

`.specitout/sdd.json`, one per repository. `sio init` writes it, merging an implementation template's defaults
under the computed values; `sio env` reads it.

| | Statement |
|---|---|
| F1 | project: string · the repository folder's name |
| F2 | kind: string or list · `definition`, `design`, `specification`, `implementation` (or `prototype`, VibeItOut's) |
| F3 | forge: string · `none` at init, or the forge chosen later |
| F4 | tiers: map tier → {repository, source?, version?, docs?, docsPrefix?} · where every tier of the product lives, relative to this repository |
| F5 | review: {preset, specify?, default?, release?} · `{"preset": "standard"}` at init |
| F6 | specVersion: string or null · the implementation's pin; `null` at init |
| F7 | upstream: map name → {repository, pin?} · the projects this one reads from (reconcile) |
| F8 | implementation: {kind, language, platforms, framework, targets, dependencies, template, profiles, build, test, lockfiles, site} · an implementation repository only |
| F9 | graduated_from, references: object, list · written by VibeItOut's graduation; read by `sio proto` |
| F10 | docs: {worktree} · a prototype's docs worktree (VibeItOut) |
| I1 | A manifest's `kind` MUST name exactly the tiers its repository holds. |
| I2 | `.specitout/sdd.json` MUST be the only place a client reads the tier paths from. |

---

#### M-LIFE-2 — Source record

`<tier source>/sources/SRC-<n>.md`, written by `sio source add` and `sio source ingest`.

| | Statement |
|---|---|
| F1 | id: string · `SRC-<n>`, the next free number in the folder |
| F2 | title: string (JSON-quoted) |
| F3 | recorded: date · the day it was written |
| F4 | file: string · the ingested file's name (ingest only) |
| F5 | body: Markdown quote · the text, every line prefixed `> `, or the asset note |
| R1 | assets: → files under `sources/assets/SRC-<n><ext>` or `sources/assets/SRC-<n>/` (0..*) |
| I1 | A source record MUST NOT be edited after it is written; a revised document is a new source. |

---

#### M-LIFE-3 — Ingest batch

`<tier source>/sources/ING-<n>.md`: one ingest batch, the unit `ingest-analyst` proposes candidates for.

| | Statement |
|---|---|
| F1 | id: string · `ING-<n>` |
| F2 | title: string · `--title`, else the first file's stem |
| F3 | recorded: date |
| F4 | sources: list · the `SRC-<n>` written by the batch |
| F5 | status: string · `pending` when written |
| F6 | issue: integer · the batch's issue, when `--issue` is given |
| R1 | sources: → M-LIFE-2 (1..*) |

---

#### M-LIFE-4 — Verification item set

`verification/V-<issue>.json` on the implementation site, with the generated `verification/index.md` beside it.

| | Statement |
|---|---|
| F1 | id: string · `V-<issue>` |
| F2 | issue: integer · the verification issue |
| F3 | work_item: string |
| F4 | items: list of {id `V-<issue>.<k>`, kind `verify&#124;accept`, ref, title, steps, expected, manual_why, replaces, replaced_by, created, created_by, events} |
| F5 | events: list of {at, actor, outcome `pass&#124;fail&#124;skip`, observed, decision, bug?} |
| F6 | accepted: {at, by} or absent |
| F7 | delivered: string · the release version that delivered the set |
| I1 | An event's `decision` MUST be true only for a `human:` actor. |
| I2 | A set MUST belong to one work item. |

---

#### M-LIFE-5 — Template metadata

`shared/templates/implementation/<id>/template.json`, beside the template's `files/`.

| | Statement |
|---|---|
| F1 | id, title: string · the folder name and a description |
| F2 | kind: string · `app`, `library`, `cli`, `service` or `other` |
| F3 | platforms, targets: list |
| F4 | framework, language: string or null |
| F5 | profiles: list · policy topics |
| F6 | build, test: string · commands, may hold placeholders |
| F7 | gitignore, scaffold, post, remove, allow: list |
| F8 | status: string · `ready` or `provisional` |
| F9 | verified: boolean · false for a template never built where it was written (default true) |
| F10 | preference: integer · ranking nudge (default 0) |
| F11 | notes: string · must contain `NOT VERIFIED` when `verified` is false |
| F12 | prototypeOnly: boolean · on `node-prototype-server`; read by no code |
| I1 | `id` MUST equal the template's folder name. |

---

#### M-LIFE-6 — Release record

`releases/v<version>.md` on the implementation site, indexed by the generated `releases/index.md`.

| | Statement |
|---|---|
| F1 | version: string |
| F2 | date: date |
| F3 | go: string · `human:<alias>` (or the configured automatic actor) |
| F4 | versions: JSON map · every project version up the chain |
| F5 | since: string · the tag compared from, or `start` |
| F6 | override: string · the PO's reason when readiness failed |
| F7 | body: notes, work items, fixes, readiness table |
| I1 | A release record MUST NOT be rewritten once written. |

## Decisions

#### ADR-LIFE-1 — Lifecycle steps are scripts with JSON output

**Context.** The same steps (draft, record, release, file intake) were described in several skills, and agents
did them differently.

**Decision.** One script per family of steps (`lifecycle.py`, `stages.py`, `promote.py`, `templates.py`).

**Consequences.** Document extraction is done with `zipfile` and regular expressions; formats it cannot read are
kept as assets for the agent.

| | Statement |
|---|---|
| D1 | Every lifecycle step that more than one skill or agent performs is a standard-library Python command that prints JSON (or compact text), and skills call it instead of describing the step. |
| O1 | rejected: steps spelled out in each skill — callers drifted apart and the prose cost context on every run. |
| O2 | rejected: third-party CLI or document libraries — each is a dependency carried forever (policy `dependencies`). |
| C1 | A skill stays under 80 lines. |
| C2 | Irreversible steps (init, handoff, reconcile, config set) are dry runs until an explicit flag. |

---

#### ADR-LIFE-2 — The platform scaffolder runs first, the template overlays it

**Context.** Generated projects copied into templates aged quickly.

**Decision.** Scaffold with the platform's tool, then overlay.

**Consequences.** A template is marked `verified: false` until it has been built on a machine with its toolchain.

| | Statement |
|---|---|
| D1 | Where a platform has its own scaffolder (`dotnet new`, `cargo`, `npm`, `gradle`), init runs it first, removes its placeholders, lays the template's files over the result and runs the template's `post` commands. |
| O1 | rejected: templates that copy a whole generated project — they go stale with each toolchain release. |
| C1 | A machine without the tool still gets the template's files; the missing command is reported to run later. |
| C2 | The scaffolder's `.gitignore` and `CLAUDE.md` are merged, not replaced. |

---

#### ADR-LIFE-3 — Prototype evidence is read from git tags

**Context.** A graduated prototype keeps living; the production analysis must be reproducible.

**Decision.** Evidence comes from the tags only.

**Consequences.** The prototype is never written by SpecItOut.

| | Statement |
|---|---|
| D1 | `sio proto` reads the prototype only at its frozen tags, with `git show <tag>:<path>`, never from its worktrees. |
| O1 | rejected: reading the prototype's worktrees — an edit after the freeze would change the evidence. |
| C1 | The prototype repository and its tags must be present; their absence is reported as a problem and blocks evidence and coverage. |

---

#### ADR-LIFE-4 — Launchers route by project kind

**Context.** SpecItOut and VibeItOut share command names; an old symlink silently ran the wrong plugin.

**Decision.** One routing wrapper for every command.

**Consequences.** VibeItOut must be installed beside SpecItOut for prototypes to work from the PATH.

| | Statement |
|---|---|
| D1 | Every command on the PATH (`sio`, `sio-docs`, `sio-policy`, `sio-cost`) is a wrapper that runs `route.sh`, which picks the plugin by the project's kind. |
| O1 | rejected: symlinks to one plugin's launcher — they shadow the other plugin in a project of its kind. |
| C1 | A prototype's docs worktree routes by the manifest of the repository it is a worktree of. |
| C2 | `check_setup.sh` reports any other entry under those names as stale. |

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.7.3 | 2026-12-16 | as built (#25): the facades api.py and query.py re-export public names and the private names callers reach, not every helper |
| 0.5.5 | 2026-12-14 | as built (#19): the helpers the lifecycle modules share are in lifecycle_common.py, which imports no sibling |
| 0.5.4 | 2026-12-14 | as built (#15): lifecycle.py is split into lifecycle_init, lifecycle_change and lifecycle_sources; it stays the entry point and re-exports their names |
| 0.2.0 | 2026-11-29 | Page created |
| 0.5.5 | 2026-12-14 | as built (#19): the helpers the lifecycle modules share are in lifecycle_common.py, which imports no sibling |
| 0.5.4 | 2026-12-14 | as built (#15): lifecycle.py is split into lifecycle_init, lifecycle_change and lifecycle_sources; it stays the entry point and re-exports their names |
| 0.2.0 | 2026-11-29 | Page created |
