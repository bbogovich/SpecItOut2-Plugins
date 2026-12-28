---
title: "Architecture: VibeItOut prototyping"
spec_version: 0.11.0
status: draft
updated: 2026-12-28
page_id: ARCH.VIBE
---

# Architecture: VibeItOut prototyping

VibeItOut adds one Python module (A-VIBE-1) to the code it shares with SpecItOut, a shell dispatcher
(A-VIBE-2), two hooks (A-VIBE-3), the sources of its skills and agents (A-VIBE-4) and four policies
(A-VIBE-5). Its stored state is the run state (M-VIBE-1), the prototype manifest (M-VIBE-2) and the trailers
of its commits (M-VIBE-3).

```mermaid
flowchart LR
  vio["bin/vio (A-VIBE-2)"] --> vibe["scripts/vibe.py (A-VIBE-1)"]
  vio --> life["scripts/lifecycle.py (shared)"]
  vio --> issues["issue client (shared)"]
  hooks["hooks (A-VIBE-3)"] --> vibe
  skills["skills and agents (A-VIBE-4)"] --> vio
  skills --> pol["policies (A-VIBE-5)"]
  vibe --> issues
  vibe --> docs["vio-docs (shared)"]
  vibe --> life
  vibe --> git[(git: main, docs, issues)]
```

#### A-VIBE-1 — Prototype command modules (scripts/vibe.py and vibe_*.py)

`VibeItOut/scripts/vibe.py` is the only program `bin/vio` and the hooks call; it holds run control, `vio commit`, the hooks and
the parser, and imports its sibling modules `vibe_init.py` (`vio init`), `vibe_health.py` (`vio health`, the code signals),
`vibe_graduate.py` (`vio graduate`) and `vibe_common.py` (the plumbing they share, importing none of them). Everything
else these call is shared with SpecItOut. It holds no long-lived state of its own beyond the run state file.

**Realizes.** F-VIBE-1, F-VIBE-2, F-VIBE-4, F-VIBE-5, F-VIBE-6, F-VIBE-7, F-VIBE-8, F-VIBE-10 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `vio init --layout prototype`, `vio run play&#124;pause&#124;stop&#124;status&#124;next`, `vio commit`, `vio health` and `vio graduate --check&#124;--freeze&#124;--to`, each printing one JSON document |
| P2 | provides: the hook handlers `hook session-start` and `hook pre-tool` (A-VIBE-3) |
| U1 | uses the issue client, through A-VIBE-2 (`vio issues show&#124;queue&#124;list&#124;dispatch`) — queue entries, dependencies, spec refs, labels |
| U2 | uses the documents tool (`lib/sio_docs.py`: `build`, `check`, `suspects`, `coverage`, `ledger status`) — the docs worktree |
| U3 | uses the shared lifecycle (`scripts/lifecycle.py`: `impl_plan`, `LAYOUTS`, `init`) — implementation templates and the SpecItOut repositories at graduation |
| U4 | uses git — branches, worktrees, commits, tags and the commit lock |
| K1 | The modules MUST use the Python standard library only. |
| K2 | The modules MUST NOT discard work: no `git reset`, no checkout or deletion of a worktree's changed files. |
| D1 | owns M-VIBE-1 (the run state) and writes M-VIBE-2 (the prototype manifest) and M-VIBE-3 (the commit trailers) |

---

#### A-VIBE-2 — vio dispatcher (bin/vio)

`VibeItOut/bin/vio` is VibeItOut's own file; the copied shared launchers (`vio-docs`, `vio-policy`,
`vio-cost`, `vio-delegate`, `_py.sh`) arrive with the build.

**Realizes.** F-VIBE-10 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `vio <verb> …`, the one command of the plugin's `bin/` |
| U1 | uses A-VIBE-1 — `run`, `commit`, `health`, `graduate`, `init --layout prototype` |
| U2 | uses the shared scripts `scripts/lifecycle.py`, `scripts/templates.py` and `scripts/issues.py` (the issue client) — every other verb |
| K1 | The dispatcher MUST be a POSIX shell script that only routes; it MUST NOT parse or check arguments beyond the verb and the prototype layout. |

---

#### A-VIBE-3 — VibeItOut hooks

Two small handlers; all of their logic is in `hook()` of `scripts/vibe.py`.

**Realizes.** F-VIBE-9 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: the SessionStart context line of a prototype |
| P2 | provides: the PreToolUse decision that keeps documents off main, code out of the docs worktree, and a frozen prototype read-only |
| U1 | uses A-VIBE-1 — `scripts/vibe.py hook session-start&#124;pre-tool` |
| K1 | The hooks MUST be declared in `hooks/vibe-hooks.json`, referenced by the `hooks` key of `.claude-plugin/plugin.json`; the shared policy guard's `hooks/hooks.json` runs beside them. |
| K2 | The session-start hook MUST never fail a session: it exits 0 and prints nothing it cannot decide. The pre-tool hook refuses the edit when it fails inside a prototype (R-VIBE-021.C6). |

---

#### A-VIBE-4 — Skills and agents sources

The sources are compiled by `VibeItOut/scripts/build_vibeitout.py`; the vault agents (`vault-librarian`,
`vault-scribe`) are SIO-Vault's and only named here.

**Realizes.** F-VIBE-1, F-VIBE-3, F-VIBE-4, F-VIBE-6, F-VIBE-7, F-VIBE-8 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: the skills `vibe-init`, `vibe-change`, `vibe-plan`, `vibe-run`, `vibe-answer`, `vibe-audit`, `vibe-status` and `vibe-graduate` (`src/skills.py` → `skills/<name>/SKILL.md`) |
| P2 | provides: the agents `prototype-planner`, `prototype-implementer`, `definition-auditor`, `design-auditor`, `specification-auditor`, `code-auditor` and `site-auditor` (`src/agents/registry.json` and `src/agents/bodies/` → `agents/<name>.md`) |
| U1 | uses A-VIBE-1 — the commands the skills and agents run |
| U2 | uses A-VIBE-5 — the policies each skill and agent loads first |
| K1 | A skill MUST name policies and commands rather than restate rules, within the word budgets of R-VIBE-024. |
| K2 | The generated `skills/` and `agents/` MUST NOT be edited by hand; `scripts/build_vibeitout.py` rewrites them. |

---

#### A-VIBE-5 — VibeItOut policies

`VibeItOut/policies/registry.json` declares the topics; the build merges them with the shared ones from
`shared/policies/`.

**Realizes.** F-VIBE-3, F-VIBE-4, F-VIBE-6, F-VIBE-8 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: the policy topics `vibe-flow`, `vibe-queue`, `vibe-audit` and `graduation`, loaded with `vio-policy need&#124;show` |
| P2 | provides: guard triggers — `vibe-flow` before `vio commit`, `vibe-queue` before `vio run play&#124;pause&#124;stop`, `graduation` before `vio graduate --freeze&#124;--to` |
| P3 | provides: extensions of the shared topics — `spec-format` on edits under `specification/(requirements&#124;architecture&#124;model&#124;decisions&#124;views)/`, `docs-sites` on edits under `implementation/narrative/` |
| K1 | Each rule MUST live in exactly one policy; the build's policy audit fails otherwise. |

## Stored entities

#### M-VIBE-1 — Run state (.specitout/run.json)

The run state is per checkout: it lives in the main worktree, not in git, so closing a session loses
nothing but is never shared through the remote.

| | Statement |
|---|---|
| F1 | state: string · required — the run state (E1–E4) |
| F2 | run: string — the run id `vibe-<YYYYmmdd-HHMMSS>`, kept across an interruption |
| F3 | since: ISO 8601 time — when the state last changed |
| F4 | history: list of {at, from, to} — the last 20 transitions |
| F5 | last_audit: {at, head, status} — written by `vio health --mark-audit` |
| F6 | frozen: {tag, docs_tag, issues_tag?, at, definition, design?, specification, known_gaps, health} — written by `vio graduate --freeze --apply` |
| E1 | stopped — nothing runs |
| E2 | playing — the queue runs |
| E3 | pausing — the current issue finishes, then the run stops |
| E4 | interrupted — stopped while an issue was held; the next play resumes it |
| I1 | The file `.specitout/run.json` MUST be untracked: listed in main's `.gitignore` and never staged by `vio commit`. |
| I2 | A missing or unreadable file MUST read as `{"state": "stopped"}`. |
| I3 | While `frozen` is set, the state MUST NOT become `playing`. |

---

#### M-VIBE-2 — Prototype manifest (.specitout/sdd.json)

Graduation writes a different manifest (SpecItOut's) in the new repositories; there `references` gains the
`Proto` entry and `graduated_from` records the freeze (R-VIBE-019).

| | Statement |
|---|---|
| F1 | project: string — the prototype's name (`--name`) |
| F2 | kind: "prototype" — what makes VibeItOut's commands recognize the repository |
| F3 | forge: string — `--forge` (default `none`) |
| F4 | docs: {branch, worktree, tiers} — the docs branch, its worktree relative to main, and the tiers in order |
| F5 | tiers: object — per item tier `{repository, source, version, docs, docsPrefix}` (in the docs worktree), and `implementation: {repository: "."}` |
| F6 | spec: string — `<worktree>/docs/specification`, the compiled specification |
| F7 | review: {preset: "prototype"} |
| F8 | health: {audit_every, thresholds} — `thresholds` is `"defaults"` or an object of overrides (R-VIBE-016) |
| F9 | labels: list — the extra label `refactor` |
| F10 | implementation: object — the template's block (`build`, `test`, `profiles`, …) and `site: {branch, worktree}` |
| I1 | `kind` MUST be `prototype` for `scripts/vibe.py` to treat the folder as a prototype. |
| I2 | `docs.tiers` MUST list `design` only when the prototype was made with a design tier. |
| I3 | The manifest MUST live on the code branch at `.specitout/sdd.json`, never in the docs worktree. |

---

#### M-VIBE-3 — Issue commit trailers

The trailers are plain git trailers in the commit message body, after the subject and a blank line.

| | Statement |
|---|---|
| F1 | Issue: #<n> — on both the docs commit and the code commit |
| F2 | Docs: <sha> — on the code commit, the docs commit made by the same `vio commit` |
| F3 | Spec-Ref: <citation> — one per spec ref, on both commits |
| F4 | No-Doc-Change: <reason> — on a code commit with no docs commit, when `--no-doc-change` was given |
| F5 | Refactor: yes — on a code commit made with `--refactor` |
| I1 | A code commit's `Docs:` MUST name a commit of the docs branch. |
| I2 | `vio health` MUST recognize issue commits by a line `Issue: #<digits>`, refactors by `Refactor: yes`, and cited changes by a line starting `Spec-Ref: `. |

## Decisions

#### ADR-VIBE-1 — Documents on an orphan docs branch in a sibling worktree

**Context.** Agents write documents continuously while building; the code history should stay readable
and the documents should travel with the repository.

**Decision.** One repository, two unrelated histories, both checked out at once.

**Consequences.** The pairing is fragile if the worktree is removed; `vio commit` names the command to restore
it.

| | Statement |
|---|---|
| D1 | A prototype keeps its documents on an orphan `docs` branch of the code's own repository, checked out as a worktree beside the code (`../<name>.docs`). |
| O1 | rejected: the documents in a folder on main — every document edit would land in the code history, and nothing would keep agents' document and code work apart. |
| O2 | rejected: a separate documents repository — a second remote to create, clone and keep in step, for a project expected to be short-lived. |
| C1 | The guard (R-VIBE-021) refuses documents on main and code in the docs worktree. |
| C2 | `vio commit` commits two worktrees and needs one lock over both indexes (R-VIBE-013). |
| C3 | The site is published from the `docs` branch (R-VIBE-005). |

---

#### ADR-VIBE-2 — The docs commit first, linked by a Docs trailer

**Context.** The issue's code and documents must be traceable to each other and to the issue.

**Decision.** Documents first, code second, linked by trailers.

**Consequences.** If the code commit itself fails after the docs commit, the docs commit stands alone; a retry
with the same issue commits the code.

| | Statement |
|---|---|
| D1 | `vio commit` commits the documents first and the code second, and the code commit names the docs commit in a `Docs:` trailer. |
| O1 | rejected: the code first — its message could not name a documents commit that does not exist yet. |
| O2 | rejected: one commit — code and documents are on different branches. |
| C1 | Changed code with no changed document is refused unless a reason is given (R-VIBE-010). |
| C2 | Every refusal comes before the first commit, so a refused call commits nothing. |

---

#### ADR-VIBE-3 — Document signals never stop the queue

**Context.** Documents in a prototype are written as built and always lag the code a little.

**Decision.** Measure the drift, but never let it block work.

**Consequences.** Between audits the documents may be behind; graduation readiness requires them settled.

| | Statement |
|---|---|
| D1 | In a prototype the code is the truth: documents are corrected to the code, and document signals (suspect citations, unstable items, untested requirements, an audit due) are amber at most, while only code signals (failing tests, large files, duplication, TODOs) can turn health red. |
| O1 | rejected: the specification as a gate on code — it would stall rapid prototyping on bookkeeping written after the code. |
| C1 | Red health holds back new feature issues until a refactor has run; amber never stops the queue (policy vibe-queue). |
| C2 | Audits settle document drift in bulk (F-VIBE-6). |

---

#### ADR-VIBE-4 — Graduation freezes and rebuilds by analysis

**Context.** The prototype shows what the product is; the product needs a stable design.

**Decision.** Evidence, not migration.

**Consequences.** The analysis is SpecItOut's work after `--to`.

| | Statement |
|---|---|
| D1 | Graduation freezes the prototype at tags and creates fresh SpecItOut repositories that reference it as `Proto`, instead of promoting its documents. |
| O1 | rejected: promoting the prototype's documents into production items — they describe the prototype's shortcuts as requirements. |
| C1 | A frozen prototype is read-only: no play, no commit, no edits (R-VIBE-018, R-VIBE-021). |
| C2 | The production project cites prototype items as `Proto:ID@version` and starts from sources, not items (R-VIBE-019). |
| C3 | Known gaps accepted at freeze travel to the new project's manifest. |

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.11.0 | 2026-12-28 | guard failures: protected files stay protected; VibeItOut in OpenCode (#45, #46, #47) |
| 0.5.2 | 2026-12-14 | as built (#13): the module is split into vibe.py, vibe_init.py, vibe_health.py, vibe_graduate.py and vibe_common.py |
| 0.2.0 | 2026-11-29 | Page created |
| 0.5.2 | 2026-12-14 | as built (#13): the module is split into vibe.py, vibe_init.py, vibe_health.py, vibe_graduate.py and vibe_common.py |
| 0.2.0 | 2026-11-29 | Page created |
