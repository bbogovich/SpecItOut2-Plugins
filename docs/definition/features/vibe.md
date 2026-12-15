---
title: "Features: VibeItOut prototyping"
def_version: 0.6.0
status: draft
updated: 2026-12-15
page_id: FEAT.VIBE
---

# Features: VibeItOut prototyping

VibeItOut is the prototype phase. The developer prompts; agents define, design, specify and queue the
work, a runner builds it one issue at a time, and the documents are written as built on a `docs` worktree
beside the code. This page lists what the developer and the agents can do with it: create or adopt a
prototype (F-VIBE-1, F-VIBE-2), turn prompts into queued issues (F-VIBE-3), run the queue (F-VIBE-4),
commit code and documents together (F-VIBE-5), keep the prototype healthy (F-VIBE-6), see where it stands
and answer questions (F-VIBE-7), graduate it into SpecItOut (F-VIBE-8), and rely on a guard and one `vio`
command (F-VIBE-9, F-VIBE-10).

### F-VIBE-1 — Create a prototype repository

**Problem.** A prototype built by agents needs its definition, specification and implementation notes
next to the code from the start, or they are never written. Setting up branches, worktrees, manifests and
session settings by hand is slow and error-prone.

**Change.** One command (or the `vibe-init` skill) makes the whole repository: code on `main`, documents on
an orphan `docs` branch checked out beside it, an empty `issues` branch, and the files a Claude Code session
needs. It shows the plan first and writes only on `--apply`.

Migrated from F-LIFE-3 of the earlier definition (SRC-18), checked against the code.

### F-VIBE-2 — Adopt an existing repository as a prototype

**Requires:** F-VIBE-1

**Problem.** Many prototypes start before anyone sets up a process. Re-creating the repository would lose
its history and its files.

**Change.** `--existing` runs the same initialization on the repository in place: nothing of the developer's
is overwritten, only the prototype's own files are added in one commit, and the documents go on a new `docs`
branch beside it. This repository was adopted this way.

### F-VIBE-3 — Turn prompts and documents into queued issues

**Problem.** Code written straight from a chat prompt leaves no record of what was asked, and nothing
orders the work.

**Change.** Every prompt goes through `vibe-change`: define, design, specify, then file and queue issues
that quote the prompt. Larger inputs (proposals, notes, a codebase to port) go through `vibe-plan`, whose
planner proposes stages for the developer to confirm. Building is left to the queue (F-VIBE-4).

Migrated from F-LIFE-3 of the earlier definition (SRC-18), checked against the code.

### F-VIBE-4 — Run the build queue under play, pause and stop

**Requires:** F-VIBE-3

**Problem.** A long queue of agent work runs across many sessions. The developer needs to start and
stop it at will, and a closed terminal must not lose what was in flight.

**Change.** A small run state (M-VIBE-1) records playing, pausing, stopped or interrupted; the queue
itself lives in the issue client. `vio run next` is asked between issues and decides what comes next. Each
issue runs in a clean agent context, so one failure stays with its issue.

Migrated from F-LIFE-3 of the earlier definition (SRC-18), checked against the code.

### F-VIBE-5 — Linked documentation and code commits

**Problem.** With code on one branch and documents on another, it is easy to commit one and forget the
other, or to sweep up another session's half-done work.

**Change.** `vio commit` is the only way an issue lands. It commits the documents first, so the code
commit can name them (`Docs:`), refuses code with no document change unless told why, and commits only the
paths it is given when several sessions share the worktrees.

### F-VIBE-6 — Health signals and audits

**Problem.** Fast prototyping piles up duplication, large files and documents that lag the code. Without a
measure, cleanup happens too late or never.

**Change.** `vio health` gives a cheap, repeatable reading from git and the files. An audit every ten issues
(by default), or when health turns amber or red, runs five auditors: four correct documents to the code, and
the code auditor files refactors for the queue. Document signals are information only (ADR-VIBE-3).

Some copies are deliberate, such as a scaffold in two project templates. The manifest names them, so the
duplicate count shows only copies worth removing, and the threshold need not be raised.

Migrated from F-LIFE-3 of the earlier definition (SRC-18), checked against the code.

### F-VIBE-7 — Status and answers to waiting questions

**Problem.** Nobody watches a prototype's queue continuously. Questions pile up silently and the
developer loses track of what changed.

**Change.** `vio run status` and the `vibe-status` skill give a five-line picture; `vibe-answer` turns the
developer's answers into re-queued issues.

### F-VIBE-8 — Graduate a prototype into SpecItOut

**Problem.** A prototype's documents are drafts written after the code. Promoting them in place would carry
the prototype's shortcuts into the product.

**Change.** Graduation checks readiness, freezes the prototype at tags, and creates fresh SpecItOut
repositories that cite it (`Proto:ID@version`) as evidence for a rebuild from scratch (ADR-VIBE-4). The
analysis then happens in SpecItOut.

Migrated from F-LIFE-3 of the earlier definition (SRC-18), checked against the code.

### F-VIBE-9 — Worktree guard and session context

**Problem.** Two worktrees of one repository look alike to an agent; a file written to the wrong one is
committed to the wrong branch.

**Change.** A guard on Edit, Write, MultiEdit and NotebookEdit refuses the wrong worktree and says where the
file belongs; a session-start line gives each session the prototype's state.

### F-VIBE-10 — One vio command for every verb

**Problem.** An agent should not need to know which script implements which verb.

**Change.** `bin/vio` is a thin shell dispatcher; every verb answers in JSON with predictable exit codes, so
skills and agents can parse results without guessing.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.6.0 | 2026-12-15 | import lines are not duplicated code (#21) |
| 0.5.0 | 2026-12-15 | dup_exclude leaves copies kept on purpose out of the duplicate count (#21) |
| 0.4.0 | 2026-12-14 | Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21) |
| 0.2.0 | 2026-11-29 | Page created |
| 0.5.0 | 2026-12-15 | dup_exclude leaves copies kept on purpose out of the duplicate count (#21) |
| 0.4.0 | 2026-12-14 | Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21) |
| 0.2.0 | 2026-11-29 | Page created |
