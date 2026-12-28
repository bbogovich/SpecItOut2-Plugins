---
title: "VibeItOut prototyping"
spec_version: 0.11.0
status: draft
updated: 2026-12-28
page_id: VIBE.1
---

# VibeItOut prototyping

The observable behaviour of VibeItOut's own commands, as built in `VibeItOut/scripts/vibe.py`,
`VibeItOut/bin/vio`, the hooks and the skill and agent sources: initialization and adoption
(R-VIBE-001 – R-VIBE-006), run control (R-VIBE-007 – R-VIBE-009), linked commits (R-VIBE-010 – R-VIBE-013),
health (R-VIBE-014 – R-VIBE-016), graduation (R-VIBE-017 – R-VIBE-019), the hooks (R-VIBE-020, R-VIBE-021),
the dispatcher and output conventions (R-VIBE-022, R-VIBE-023), and the skills and agents (R-VIBE-024).
The issue client, `vio-docs` and the build are specified in their own areas.

Every command prints one JSON document and exits 0, 1 (refusal) or 2 (bad usage); these requirements name
the JSON keys and messages the code produces.

### R-VIBE-001 — Prototype initialization: arguments, dry run and refusals

Initialization is two-phase: the plan is always computed in full (including the template choice), and
`--apply` writes it. Refusals happen before anything is written. The template machinery is SpecItOut's,
shared through `scripts/lifecycle.py`.

---

### R-VIBE-002 — Prototype initialization: branches, worktree and commits

**Requires:** R-VIBE-001

The documents branch is created as an orphan worktree so that it shares no history with the code
(ADR-VIBE-1); the issues branch is an orphan too, holding the issue client's history.

---

### R-VIBE-003 — Prototype manifest and documentation configuration

The manifest on main tells every client where the documents are; `docs.json` in the docs worktree tells
`vio-docs` how the tiers cite each other. Cross-tier prefixes are declared external so a citation into another
tier resolves instead of failing the check.

---

### R-VIBE-004 — Session files: settings, CLAUDE.md and .gitignore

These are the files a Claude Code session in the prototype reads first. A project enables exactly one of
SpecItOut and VibeItOut, so a settings file that already enables SpecItOut stops the initialization.

---

### R-VIBE-005 — Pages workflow and the developer's description

A new repository has no remote yet, so only `--forge github` gives it the workflow; an adopted one is
detected from its `origin`. The Pages source must be set to GitHub Actions in the repository's settings.

---

### R-VIBE-006 — Adopting an existing repository

**Requires:** R-VIBE-002

Adoption is initialization without the template: the developer's files and branch stay as they are.
The clean-tree rule keeps the adoption commit free of unrelated work.

---

### R-VIBE-007 — Run state transitions

Pausing is cooperative: the current issue finishes and `vio run next` then stops the run. Stopping
while an issue is held marks the run interrupted so the next play recovers it first (policy vibe-queue).

---

### R-VIBE-008 — Choosing the next issue

**Requires:** R-VIBE-007

`vio run next` is asked between issues, never in the middle of one. A dependency on another project's
issue waits for a person, since the runner cannot see that project's queue.
A red prototype is cleaned up before it grows. Only the developer overrides that, for one run.

---

### R-VIBE-009 — Run status

**Requires:** R-VIBE-007

The status combines the run state with the issue client's queue and open issues, so the developer
sees in one call what is running, waiting and asking.

---

### R-VIBE-010 — Commit preconditions and refusals

Every refusal happens before the first commit, so a refused `vio commit` leaves both branches as they
were. The build runs first so the compiled site is part of the document changes.

---

### R-VIBE-011 — Commit order and trailers

**Requires:** R-VIBE-010

The trailers (M-VIBE-3) are what `vio health` and graduation later read: issue commits, refactors, and
which files a cited change touched.

---

### R-VIBE-012 — Commit path selection

**Requires:** R-VIBE-010

Naming paths is how concurrent sessions (the chat session, the runner, several auditors) avoid
committing each other's work (policy vibe-flow).

---

### R-VIBE-013 — Commit lock

Both worktrees share one git directory, so one lock file there serializes every session's commits.
The ten-minute limit recovers from a crashed holder.

---

### R-VIBE-014 — Health: code signals

The signals are cheap, deterministic and language-neutral: they read only git history and file text,
so they work for any prototype. Only these code signals can turn health red (ADR-VIBE-3).

`dup_exclude` is for copies kept on purpose. An excluded file is not compared at all, so a copy of its text in
a file that is not excluded is not counted either: keep the globs narrow.

Files that use the same libraries begin with the same import lines; that is no copy worth removing, so import
lines are skipped before runs are compared. The rule reads one line at a time: the inner lines of an import
list spread over several lines still count.

---

### R-VIBE-015 — Health: document and process signals

These signals are information: the documents lag the code by design between audits (policy vibe-flow),
so they suggest an audit but never stop the queue.

---

### R-VIBE-016 — Health: configuration, test run and audit mark

Thresholds live in the prototype's own manifest so each project can tune them, for instance a larger
line limit for generated data or per-theme stylesheets. `suspects_amber` is among the defaults but no signal
reads it: any suspect is amber.

---

### R-VIBE-017 — Graduation readiness check

The check covers what a tool can decide; what it cannot (every behaviour defined, every module
explained) is the auditors' work before graduation (policy graduation).

---

### R-VIBE-018 — Freezing a prototype

A tag names one commit, so the code, the documents and the issue history each get their own. The
frozen record is what the production project's analysis reads.

---

### R-VIBE-019 — Initializing the SpecItOut repositories

**Requires:** R-VIBE-018

The new repositories start empty of items: the prototype is a reference to analyse, cited as
`Proto:ID@version`, not content to copy (ADR-VIBE-4).

---

### R-VIBE-020 — Session-start context line

The line gives every new session, the runner's included, the prototype's state without a tool call.

---

### R-VIBE-021 — Worktree guard

Bash commands are not guarded here; the shared policy guard (`hooks/hooks.json`) runs beside this one.

---

### R-VIBE-022 — Verb routing in bin/vio

The dispatcher holds no logic beyond routing, so each verb's behaviour is specified where it is
implemented.

---

### R-VIBE-023 — Output, exit codes and project discovery

One JSON document per call lets skills and agents read results without parsing prose; exit code 2 tells
an agent its call was malformed rather than refused.

---

### R-VIBE-024 — Skills and agents

Skills are short and name the policies and commands their steps need; the rules themselves live once,
in the policies (A-VIBE-5).

---

### R-VIBE-025 — Health: screens without a mockup

**Requires:** R-VIBE-014, R-DOCS-031

Decision 1 on issue #6 counts screens without a mockup in health as well as in coverage. Health reads the same
JSON as `vio-docs mockups`, so the two never disagree. Like the other document signals it is information
that brings the audit forward; the hard stop is the check error and the issue client's refusal.

---

### R-VIBE-026 — VibeItOut design steps: a mockup per screen

**Requires:** R-VIBE-024, R-DOCS-031, R-ISSUE-032

Issue #6 traced the gap to the steps: `vibe-flow` asked for "a mockup when one helps", and none of
`vibe-change`, `vibe-plan`, `prototype-planner` or `prototype-implementer` asked for one. The as-built
screenshot of vibe-flow then became the first picture of a screen, after it was built.

The steps now draw a mockup when the screen is designed, before its issues are filed; the issue client's
gate (R-ISSUE-032) catches any step that forgets. The design audit is the backfill: HackCAD-sized tiers are
migrated with one bulk exemption (R-DOCS-031), and each audit replaces exemptions with real mockups.

---

### R-VIBE-027 — VibeItOut in OpenCode

**Requires:** R-PLUG-024, R-PLUG-025, R-VIBE-021

VibeItOut had no OpenCode adapter: a prototype opened there had the skills, if installed by hand, but no guard and
no `vio` commands on the PATH. The installer already handles any plugin with a `hosts/opencode/<name>/` folder, so
this adds the adapter and its launcher.

The adapter is generated from one source (C2), so a fix to the relay reaches both plugins.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.11.0 | 2026-12-28 | guard failures: protected files stay protected; VibeItOut in OpenCode (#45, #46, #47); New R-VIBE-027: VibeItOut in OpenCode |
| 0.10.3 | 2026-12-20 | as built (#31): C5, health survives an unreadable design tier with mockups_unavailable; the pack advice is given only with a missing screen |
| 0.8.0 | 2026-12-19 | New R-VIBE-026: VibeItOut design steps: a mockup per screen |
| 0.7.0 | 2026-12-15 | import lines are not duplicated code (#21) |
| 0.6.0 | 2026-12-15 | dup_exclude leaves copies kept on purpose out of the duplicate count (#21) |
| 0.5.1 | 2026-12-14 | audit (#12): clauses and test cases as built; audit (#12): test cases name the tests that verify them |
| 0.5.0 | 2026-12-14 | Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21) |
| 0.3.0 | 2026-12-14 | Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19); vio commit with one side named commits only that side (SRC-20) |
| 0.2.0 | 2026-11-29 | Page created |
| 0.10.3 | 2026-12-20 | as built (#31): C5, health survives an unreadable design tier with mockups_unavailable; the pack advice is given only with a missing screen |
| 0.8.0 | 2026-12-19 | New R-VIBE-026: VibeItOut design steps: a mockup per screen |
| 0.7.0 | 2026-12-15 | import lines are not duplicated code (#21) |
| 0.6.0 | 2026-12-15 | dup_exclude leaves copies kept on purpose out of the duplicate count (#21) |
| 0.5.1 | 2026-12-14 | audit (#12): clauses and test cases as built; audit (#12): test cases name the tests that verify them |
| 0.5.0 | 2026-12-14 | Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21) |
| 0.3.0 | 2026-12-14 | Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19); vio commit with one side named commits only that side (SRC-20) |
| 0.2.0 | 2026-11-29 | Page created |
