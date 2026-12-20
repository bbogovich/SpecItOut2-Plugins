---
title: "Features: Issue client"
def_version: 0.7.0
status: draft
updated: 2026-12-19
page_id: FEAT.ISSUE
---

# Features: Issue client

The issue client is how agents, people and the desktop app keep a project's issues: on an orphan `issues`
branch of the project's own repository, through one command line (`sio issues …`, or `vio issues …` in a
VibeItOut prototype) and a loopback HTTP API, with the process's gates enforced by the client itself. A
project may keep its issues locally or on GitHub or Gitea, kept in step both ways, and moved there later with
every number intact. A durable work queue lets runs claim, work and finish issues without colliding.

### F-ISSUE-1 — Issues kept in the repository

**Problem.** Issues kept only on a forge are lost with the forge, cannot be read offline, and are invisible to
a project that has no forge at all. Issues kept as files in the code tree pollute the code history.

**Change.** The client stores issues as small Markdown files on an orphan `issues` branch, worked through a
worktree of its own, one commit per change. A local project is complete with that; a forge project
synchronises it (F-ISSUE-6). The database the client also keeps is only an index and can be rebuilt.

Migrated from R-ISSUE-004 of the earlier specification (SRC-17); the earlier F-FORG-1 (SRC-18) is partly
carried by F-ISSUE-6 and F-ISSUE-7.

### F-ISSUE-2 — One issue client for agents, people and the app

**Problem.** If the app, the skills and the agents each talked to issues their own way, every rule (who may
approve, what an implementation issue must cite) would have to be implemented and kept in step several times.

**Change.** One client, one set of operations, two front ends: the `sio` command line and a GitHub-shaped
HTTP API that the app launches. Output is always JSON. A VibeItOut prototype reuses the client unchanged
through a small shim.

Migrated from R-ISSUE-002 and R-ISSUE-003 of the earlier specification (SRC-17).

### F-ISSUE-3 — Lifecycle labels and gates the client enforces

**Problem.** A gate that depends on an agent remembering it is not a gate. Labels are how the process moves
an issue along, so a wrong label silently skips review, approval or diagnosis.

**Change.** The client owns the vocabulary per project kind and checks every label change, at creation, by
command and when it arrives from a forge (F-ISSUE-6). Approval stays a human act.

Migrated from R-ISSUE-008, R-ISSUE-009 and R-ISSUE-011 of the earlier specification (SRC-17).

### F-ISSUE-4 — Priority, dependencies, labels and search

**Problem.** The queue analyst and the developer order work by urgency and dependency, and an agent that has
to open every issue file to find the relevant ones spends its context on reading.

**Change.** Priority and `depends-on` are issue fields, dependencies are indexed relations, and every read
is served from the index as compact summaries.

Migrated from R-ISSUE-010 and R-ISSUE-012 of the earlier specification (SRC-17).

### F-ISSUE-5 — A durable work queue with run ownership

**Problem.** A session that crashes in the middle of work, or two sessions picking the same issue, are the
expensive failures of agent work: lost progress, or conflicting changes to one issue.

**Change.** The queue is a file on the `issues` branch, written only by the client. Entries carry a run id
from which liveness can be read without a heartbeat; the run holding an issue is the only one that may
change it; outcome labels close the loop.

Migrated from R-ISSUE-015 to R-ISSUE-018 and R-ISSUE-030 of the earlier specification (SRC-17).

### F-ISSUE-6 — Two-way sync with GitHub and Gitea

**Problem.** People like to work on the forge; agents need the client's rules and an offline record. A
forge-authoritative design would let a forge edit skip every gate.

**Change.** The branch stays authoritative (ADR-ISSUE-1). Sync is a three-way comparison per field against a
baseline stored in each issue file. Rules are checked on forge changes exactly as on client writes.

Migrated from F-FORG-1 of the earlier definition (SRC-18), for GitHub and Gitea only; its temporary offline
ids (G9), keychain credentials (G3) and rate-limit handling (G8) were not built. Also from R-ISSUE-006,
R-ISSUE-024 to R-ISSUE-026 of the earlier specification (SRC-17).

### F-ISSUE-7 — Choosing, creating or migrating to a forge

**Problem.** Forge numbers are assigned by the forge and shared with pull requests, so moving issues later
can break every `#n` reference; and an agent that silently switched a project to a forge would make a
decision that is the developer's.

**Change.** The client detects the forge the remote points at but never acts on it alone: it asks
(through the skills), then migrates with the same numbers or refuses (ADR-ISSUE-4).

Partly migrated from F-FORG-1 of the earlier definition (SRC-18).

### F-ISSUE-8 — Implementation state derived from commits

**Problem.** A label is an assertion; a commit is evidence. Issues filed as "to do" for work already
committed, or labelled done with nothing committed, mislead the queue.

**Change.** The indicator is computed on every read from the repository's history and the issue's
`implemented-by` links, and a check lists the contradictions for a person to look at.

Migrated from R-ISSUE-029 of the earlier specification (SRC-17).

### F-ISSUE-9 — Anchored issues and page notes

**Problem.** "Section 3 is wrong" loses its meaning as soon as the page changes, and many remarks on a page
are not worth an issue.

**Change.** Anchors record where on a page something was raised, precisely enough to find the block again.
Notes are lighter than issues: written once, listed per page, promoted when they turn out to matter.

### F-ISSUE-10 — Issues citing a screen without a mockup are not ready

**Requires:** F-DOCS-12, F-ISSUE-3, F-ISSUE-5

**Problem.** Issues were queued and built from screens that had never been drawn (SRC-24); the as-built
screenshot then became the first picture of the screen, after the fact.

**Change.** The developer decided that such issues are refused at `ready` and at the queue, naming the
screens. An exemption with its reason is the only way past, so every exception is written down in the
design tier. A design tier that has not yet named its pack is not gated, which lets existing projects keep
building until they migrate (F-DOCS-12).

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.7.0 | 2026-12-19 | New F-ISSUE-10: Issues citing a screen without a mockup are not ready |
| 0.2.0 | 2026-11-29 | Page created |
| 0.2.0 | 2026-11-29 | Page created |
