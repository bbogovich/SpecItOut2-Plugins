---
title: "Issue client"
spec_version: 0.10.1
status: draft
updated: 2026-12-20
page_id: ISSUE.1
---

# Issue client

What the issue client (`runtime/specitout/issues/`, reached through `sio issues …` and `sio notes …`, and
through `vio` in a prototype) does, as built: project resolution, the stored format on the `issues` branch,
the command-line and HTTP contracts, the lifecycle gates, the work queue, two-way forge sync, forge choice
and migration, the commit indicator, and anchors and page notes. Each requirement names the tests that check
it. Requirement numbers follow the earlier specification's R-ISSUE numbering where the subject is the same
(the code's comments cite those numbers); requirements of the management app's user interface are not here.

### R-ISSUE-001 — Project resolution and kind

The manifest `.specitout/sdd.json` is the one marker that a repository is set up for SpecItOut; its absence
means "not configured", never "no forge". `kind` decides which issue types and labels are valid
(R-ISSUE-009). A VibeItOut prototype has `kind: prototype`, which the SpecItOut client refuses; VibeItOut's
`vio` runs the same client through `VibeItOut/scripts/issues.py`, which patches project resolution to show
the prototype as an implementation project. The view never reaches the file (R-ISSUE-027.C7).

GitLab is not implemented: a GitLab project is reported as unsupported rather than read as local, which
would split its issue record in two.

Migrated from R-ISSUE-001 and R-ISSUE-022 of the earlier specification (SRC-17); GitLab support itself
(the rest of that earlier item) was not built and is dropped.

---

### R-ISSUE-002 — Issue and comment files

One file per issue and one per comment makes the thread additive by construction: a new comment is a new
file and can never change an earlier one. Numbers are padded for reading but parsed for ordering, so
comment 100 follows comment 99. The front-matter codec is a deliberately small YAML subset with no
library (ADR-ISSUE-5); keys it cannot parse are kept as their raw lines, so a field written by a newer
client survives an older one.

---

### R-ISSUE-003 — Command-line output contract

An agent that parses an empty standard output as "nothing found" would misread a failure as success, so even
argparse's usage errors are turned into JSON. The exit code separates a refusal (1) from a malformed call (2).

Migrated from R-ISSUE-003 of the earlier specification (SRC-17).

---

### R-ISSUE-006 — The issues branch store

The branch shares no history with the code, so issue churn never appears in the code log. It is created with
git plumbing (`mktree`, `commit-tree`, `update-ref`) rather than `checkout --orphan`. The client writes only
through its own worktree, never a developer's checkout.

A write is the commit. Everything after it — the index, the push — is a cache or a notification; reporting
it as failed would invite a retry, and a retried create is a duplicate issue.

Migrated from R-ISSUE-004, R-ISSUE-005 and R-ISSUE-006 of the earlier specification (SRC-17).

---

### R-ISSUE-007 — Loopback HTTP API

A loopback server is reachable from any web page the user visits, so binding to 127.0.0.1 is not enough:
the Host check blocks DNS rebinding, the Origin check cross-site requests, and the token everything else.
The app passes the token on standard input, because a command-line token is visible to every local user in
`ps`. The server holds no issue logic: every route calls the same operation the CLI calls.

Migrated from the client-side clauses of R-ISSUE-007 of the earlier specification (SRC-17); its app clauses
are the management app's.

---

### R-ISSUE-008 — Creation and approval gates

**Requires:** R-ISSUE-009

The gates live in the client, so the CLI, the HTTP API and a forge edit (R-ISSUE-025.C5) all meet them.
An agent's issue waits for a person at `under-review`; an agent that files a complete issue (what to do, how
to tell it is done, its spec references) may file it at `ready` instead, which saves a review pass with
nothing to decide. To accept an `under-review` implementation issue, a person moves it to `ready`:
`approved` there means only a change signed off after `in-review`.

Migrated from R-ISSUE-008 of the earlier specification (SRC-17). As built, an agent's issue opens at
`under-review`, not `ready` as the earlier item said; its `spike` rule was not built.

---

### R-ISSUE-009 — Issue types and lifecycle labels per kind

**Requires:** R-ISSUE-001

The kind decides the vocabulary. A consolidated or standalone repository holds several tiers, and each
issue then takes the tier of its type; a design or definition issue follows the document lifecycle, which
ends at `applied`.

Migrated from R-ISSUE-009 of the earlier specification (SRC-17). As built the specification tier also has
`architecture`, and the design tier `design` and `design-request`; the earlier item's label picker is the
app's.

---

### R-ISSUE-010 — Topical labels and forge label provisioning

A local project has no label list of its own, so the manifest declares one; a forge enforces its own list,
and a forge refuses labels it does not define, so the client names the fix before the forge's error would
surface. Provisioning is idempotent and never recolours what someone may have recoloured on purpose.

Migrated from R-ISSUE-010 of the earlier specification (SRC-17) and F-FORG-1 G6 of the earlier definition
(SRC-18); as built, provisioning is an explicit command, not part of the first sync.

---

### R-ISSUE-011 — Human comments are feedback on document-tier issues

A person's comment on a document-tier issue is the developer steering it, so the issue goes back to the agent
that owns the next step. Settled decisions (`approved`, `applied`, `deferred`) are left alone.

Migrated from R-ISSUE-011 of the earlier specification (SRC-17), extended as built to the definition and design tiers.

---

### R-ISSUE-012 — Priority and dependencies

A dependency on another project's issue is common (an implementation issue waiting on a specification
issue), and that project may not be indexed on this machine, so it is stored as written. Grouping and
waves over the dependency graph are computed by `sio plan`, outside the issue client.

Migrated from R-ISSUE-012 of the earlier specification (SRC-17); its derived groups and the earlier R-ISSUE-013
(grouped queue view) are the app's and `sio plan`'s.

---

### R-ISSUE-013 — Comments, edits, close and reopen

The body is the issue as reported; an agent adds what it learns as comments. A comment is never rewritten
by an agent either, so the thread never contradicts itself. On a forge project a comment is edited on the
forge and comes back with the next sync.

Migrated from R-ISSUE-002 of the earlier specification (SRC-17), for the client.

---

### R-ISSUE-015 — The work queue file

The queue is on the branch, not in the index, so rebuilding the index cannot lose queued work, and a crash
leaves it exactly as it stood. The run id carries its owner's pid so that liveness can be read without a
heartbeat (ADR-ISSUE-3); a one-shot `sio issues enqueue` names no owner, because its pid is gone the moment
it returns.

Migrated from R-ISSUE-015 of the earlier specification (SRC-17); the `research` action was not built.

---

### R-ISSUE-016 — Queue triggers and their gates

**Requires:** R-ISSUE-015

A partly queued batch is the worst outcome: some issues claimed, the rest free for a second run. A bug
reaches implementation from `diagnosed` without passing `ready`, so it need not be relabelled to be queued.

Migrated from R-ISSUE-016 of the earlier specification (SRC-17). Its app clauses are the app's;
the `verify` and `research` gates were not built.

---

### R-ISSUE-017 — Queued issues are locked against other runs

**Requires:** R-ISSUE-015

The lock is against other runs, not against everyone: the run doing the work must be able to move its issue
along. It lives in the client, so the HTTP API and a second app window inherit it.

Migrated from R-ISSUE-017 of the earlier specification (SRC-17).

---

### R-ISSUE-018 — Run lifecycle, staleness and resume

**Requires:** R-ISSUE-015

An implement entry is finished at the human gate (`implemented` or `in-review`), not when the issue closes:
a held entry would make the client refuse the person's own `approved`. A pid that has been reused reads as
alive, which keeps the entry locked until someone cancels it — the safe direction. A process ending is never
by itself taken as completion; a gone run whose issue already shows the outcome is settled on read.

Migrated from R-ISSUE-018 of the earlier specification (SRC-17). The app's orphaned entries and release confirmations are the app's; `verify` and `research` actions were not built.

---

### R-ISSUE-021 — Forge clients and credentials

Tokens live outside the repository because sdd.json is committed. The environment wins so a one-off run or
CI can override; the signed-in forge CLI is the last fallback, so a developer who has run `gh auth login`
needs nothing else. The REST clients use `urllib` only and are exercised against a stub forge in the tests;
the module says so (UNVERIFIED AGAINST REAL SERVERS).

Migrated from F-FORG-1 G3 and G4 of the earlier definition (SRC-18); as built, credentials are not kept in the
keychain, and there is no separate agent token.

---

### R-ISSUE-023 — The issue index and reads

The index exists for context economy: agents ask for summaries and filters instead of reading files. It is
never a source of truth (ADR-ISSUE-2), so losing it costs a resync, not history. The desktop app watches the
database file, which is why reads must not write it.

Migrated from the index clauses of R-ISSUE-006 and the client side of R-ISSUE-023 of the earlier specification (SRC-17).

---

### R-ISSUE-024 — Two-way forge sync

**Requires:** R-ISSUE-006, R-ISSUE-021

Three-way comparison against a stored baseline is what lets both sides be edited: without it a change
cannot be told from an old value. The baseline lives in the issue file, so it survives a lost database or a
move to another machine. Comments are reconciled separately, because a forge cannot renumber its comments.

Migrated from R-ISSUE-024 of the earlier specification (SRC-17), with the comment-order clauses of the earlier
R-ISSUE-025 merged in.

---

### R-ISSUE-025 — Sync conflicts and gates on forge changes

**Requires:** R-ISSUE-024, R-ISSUE-008

Sync never picks a winner: both values stay, both sides see the diff, and the person (or the
`sdd-issue-sync` skill) writes the chosen value. A forge edit is a write like any other and meets the same
gates; `approved` from the account the client's token writes with is an agent's approval and is refused.

Migrated from R-ISSUE-025 of the earlier specification (SRC-17); its skill clauses belong to the skill,
and its card display to the app.

---

### R-ISSUE-026 — Offline writes and sync status

**Requires:** R-ISSUE-024

Every write lands on the branch first; the forge is told at once if it can be reached, and otherwise at the
next sync. Creation is the exception, because the forge assigns the number. The app shows the status
fields on its project cards; the client only records and reports them.

Migrated from the offline-write clauses of R-ISSUE-006 and the client side of R-ISSUE-026 of the earlier specification (SRC-17);
the app's sync schedule and Refresh button are the app's. Offline creation with temporary ids (F-FORG-1 G9,
SRC-18) was not built.

---

### R-ISSUE-027 — Forge choice

The client detects what the remote points at but never chooses: switching a project's issue backend is the
developer's decision, which the skills ask for. Declining is recorded so nobody asks again. The manifest is
rewritten field by field from disk, because the in-memory manifest may be a caller's view (the prototype
shim presents `kind: implementation`).

---

### R-ISSUE-028 — Migration onto a forge and repository creation

**Requires:** R-ISSUE-027, R-ISSUE-024

Issues and pull requests share one number sequence on a forge, and it only increases, so local #n can be
forge #n only in a repository that has used no number yet — or only numbers this migration used before it
was interrupted, which is how a rerun resumes (ADR-ISSUE-4). Everything but the creation fields (closing,
assignees, metadata, comments) is left to the ordinary sync that follows.

---

### R-ISSUE-029 — Commit indicator and queue check

`SpecItOut-Specification#7` names another project's issue and does not count; `(#7)`, `fixes #7` and
`SpecItOut#7` (the project's own name) do. The thread rules are deliberately loose heuristics: the check
surfaces a label for a person to look at and never changes one.

Migrated from the client side of R-ISSUE-029 of the earlier specification (SRC-17); the card and filter
display are the app's.

---

### R-ISSUE-030 — Planned entries and dispatch

**Requires:** R-ISSUE-016, R-ISSUE-012

Planning is "add to queue" without starting: it locks nothing, because no run exists that could be working
on the issue. Starting is a separate act that re-checks every gate, since the issue may have moved since it
was planned. `seq` is never renumbered; the order each run is to work in is reported as `order`.

Migrated from R-ISSUE-030 of the earlier specification (SRC-17); the `research` action was not built.

---

### R-ISSUE-031 — Anchors and page notes

An anchor that cannot be followed back to its block is worse than none, because a reviewer would read the
wrong passage with confidence; hence the strict checks. A note is written once and carries no lifecycle;
a reply or a correction is another note. Promotion is two commits, and the link on the new issue lets an
interrupted promotion finish instead of filing a duplicate.

---

### R-ISSUE-032 — Ready and the queue refuse screens without a mockup

**Requires:** R-ISSUE-008, R-ISSUE-016, R-DOCS-030

The developer decided that a screen with neither a mockup nor an exemption refuses `ready` and the queue for
the issues that cite it, and that the refusal names the screens (issue #6). An issue cites a screen directly
(vibe-flow puts the design items a requirement implements among the issue's spec-refs) or through a
requirement's `design:` key; both are followed, so an issue that cites only its requirement is still gated.

There is no `--allow-red`-style override. `--allow-red` lets a developer run features past a code-health
signal for one run, leaving nothing behind; a mockup gate with such a flag would recreate the silent hole the
issue reports. The exemption is the override: it is a one-line reason recorded on the screen, visible on the
site and to the design audit.

The gate lives in the issue operations rather than in the skills, so no path around it exists: the CLI of
both plugins and the app's HTTP API all call the same functions. It reads the documents with the shared
library the plugins ship beside the issue client (`lib/sio_tiers.py`, `lib/sio_pages.py`); the client stays
usable, and says the gate was not applied, where that library is not present. Entries already planned before
a pack was named are not cancelled: the gate applies to new transitions, and `check` already fails on the
screens themselves.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.10.1 | 2026-12-20 | as built (#29): the runner's own moves are not gated (C9); a refused batch names every issue (C10); tests named |
| 0.5.0 | 2026-12-14 | Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21) |
| 0.2.0 | 2026-11-29 | Page created |
| 0.5.0 | 2026-12-14 | Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21) |
| 0.2.0 | 2026-11-29 | Page created |
