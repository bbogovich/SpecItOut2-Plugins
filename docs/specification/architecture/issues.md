---
title: "Architecture: Issue client"
spec_version: 0.7.3
status: draft
updated: 2026-12-16
page_id: ARCH.ISSUE
---

# Architecture: Issue client

The issue client is a standard-library Python package, `runtime/specitout/issues/`, with two front ends — the
`sio` command line (A-ISSUE-1) and a loopback HTTP server (A-ISSUE-12) — over one set of operations
(A-ISSUE-2). Those operations use a pure rules module (A-ISSUE-3), the branch store (A-ISSUE-4), a
rebuildable SQLite index (A-ISSUE-5), project resolution (A-ISSUE-6), the queue logic (A-ISSUE-7), and, for
forge projects, the REST clients (A-ISSUE-8), the two-way sync engine (A-ISSUE-9) and forge choice and
migration (A-ISSUE-10). The commit indicator (A-ISSUE-11) reads git. VibeItOut runs the same client through
a shim (A-ISSUE-13).

#### A-ISSUE-1 — Issue command line

The `sio` entry point (`python3 -m specitout.sio`, launched by the plugins' `bin/sio` and VibeItOut's
`vio`). Its `docs` and `spec` groups belong to other areas; this element covers the issue client's groups.

**Realizes.** F-ISSUE-2 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: the `sio` command groups `issues`, `notes` and `config` (`runtime/specitout/sio.py`: `build_parser`, `run`, `main`) |
| P2 | provides: the output contract of R-ISSUE-003 — one JSON document on standard output, exit codes 0, 1 and 2 |
| U1 | uses A-ISSUE-2 — every `issues` and `notes` command is one call to an issue operation |
| U2 | uses A-ISSUE-10 — `issues forge` and `issues migrate` |
| K1 | The issue command line MUST contain no issue rule of its own; it parses arguments and maps them onto issue operations. |
| K2 | The issue command line MUST read defaults for `--actor` and `--run` from `SPECITOUT_ACTOR` and `SPECITOUT_RUN`. |

---

#### A-ISSUE-2 — Issue operations

The single implementation behind the CLI and the HTTP API. A write is: take the store lock, read, change,
record sync state, commit, reindex the one issue, release, push (forge projects), and report the summary.

The module is split by concern, in one direction only: `_ctx.py` (`Context` and shared helpers) is imported by
`issue_write.py` (the issue writes), which `queue_api.py` (the work queue) and `notes.py` (page notes) build on,
and `api.py` imports them all and re-exports every public name (and the one private name a test reaches), so CLI,
HTTP server, migration and tests keep calling `api.<name>`; the private helpers the modules share are imported from their own module (#25). No module imports `api`, so there is no import cycle.

**Realizes.** F-ISSUE-1, F-ISSUE-3, F-ISSUE-4, F-ISSUE-5, F-ISSUE-9 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: the issue operations `list_issues`, `show`, `comments`, `labels`, `provision_labels`, `create`, `comment`, `label`, `edit`, `edit_comment`, `close`, `reopen`; the reads and `provision_labels` are in `runtime/specitout/issues/api.py`, the writes in `issue_write.py` |
| P2 | provides: the queue operations `queue`, `queue_check`, `enqueue`, `dispatch`, `queue_start`, `queue_finish`, `cancel`, `resume` (`runtime/specitout/issues/queue_api.py`) |
| P3 | provides: `sync`, `sync_status`, and the note operations `notes_list`, `notes_add`, `notes_edit`, `notes_promote` (`notes.py`; `sync` and `sync_status` stay in `api.py`) |
| P4 | provides: `Context`, holding the configuration, one index connection and project resolution for one invocation, with the helpers the operation modules share (`_ctx.py`) |
| P5 | provides: `api.py` as the one import point: every public name keeps its name there, re-exported from `issue_write.py`, `queue_api.py`, `notes.py`, `_ctx.py` and `store.py`; a private helper is re-exported only where a caller or test reaches it through `api` (`_mutate_local`), and the others are imported from their own modules |
| U1 | uses A-ISSUE-3 — validation and the lifecycle rules |
| U2 | uses A-ISSUE-4 — reads and locked writes on the branch |
| U3 | uses A-ISSUE-5 — summaries and filters |
| U4 | uses A-ISSUE-7 — queue vocabulary, gates and derived state |
| U5 | uses A-ISSUE-9 — pushing after a write, and two-way sync |
| U6 | uses A-ISSUE-8 — creation on the forge and label checks |
| U7 | uses A-ISSUE-11 — the commit indicator |
| K1 | Each operation MUST return a JSON-serialisable dict and raise `IssueError` for anything it refuses. |
| K2 | Each write MUST commit to the branch before it updates the index or pushes, and MUST NOT report failure for a step after the commit. |
| K3 | The queue lock and the queue gates MUST be checked here, not in a front end, so every caller inherits them. |

---

#### A-ISSUE-3 — Issue model and rules

Every rule the client enforces is written once here and used by creation, label changes and sync's checks
on forge changes alike.

**Realizes.** F-ISSUE-3, F-ISSUE-4, F-ISSUE-9 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: the vocabulary — types per tier, lifecycle labels per kind, priorities, close reasons, actor pattern, key orders (`runtime/specitout/issues/model.py`) |
| P2 | provides: the rules `require_actor`, `validate_type_for_kind`, `validate_lifecycle_for_kind`, `validate_lifecycle_for_type`, `starting_label`, `check_lifecycle_transition`, `validate_links`, `validate_priority`, `validate_depends_on`, `validate_anchor`, `valid_page` |
| P3 | provides: `IssueError`, the refusal carrying a message fit to show the caller |
| K1 | The model MUST be pure: no file, git or network access. |

---

#### A-ISSUE-4 — Issues branch store

Everything the client persists lives here, as Markdown files committed on an orphan branch.

**Realizes.** F-ISSUE-1 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `LocalStore` — issue, comment, note and queue files on the `issues` worktree, with `locked()`, atomic writes and one commit per write (`runtime/specitout/issues/store.py`) |
| P2 | provides: the git mechanics — orphan branch, dedicated worktree, commit with fallback identity (`runtime/specitout/issues/gitops.py`) |
| P3 | provides: the front-matter codec — a YAML subset that keeps unknown keys verbatim (`runtime/specitout/issues/frontmatter.py`) |
| U1 | uses A-ISSUE-7 — the queue file's key order |
| D1 | owns: M-ISSUE-1, M-ISSUE-2, M-ISSUE-3, M-ISSUE-4 as files on the `issues` branch |
| K1 | The branch store MUST never write through a developer's checkout of the `issues` branch. |
| K2 | Callers MUST hold `locked()` while writing. |

---

#### A-ISSUE-5 — Issue index

A cache for context economy and for the app's database watch. Its sync outcome columns and the forge-seen
marks are bookkeeping that a lost database only resets.

**Realizes.** F-ISSUE-1, F-ISSUE-4 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `connect`, `reindex_project`, `upsert_issue`, `query`, `summary`, `issue_row`, `comment_rows`, note and anchor lookups, `record_sync`, `sync_status`, `forge_seen`, `touch_queue` (`runtime/specitout/issues/index.py`) |
| D1 | owns: the SQLite database at `issues.db` — tables `projects`, `workspace_members`, `issues`, `comments`, `labels`, `relations`, `anchors`, `notes`, `forge_seen` and the FTS5 table `issues_fts` |
| K1 | The issue index MUST hold nothing that cannot be rebuilt from the branches, apart from the sync outcome and the forge-seen cache. |

---

#### A-ISSUE-6 — Project resolver

Turns a path or name into a project, its tiers and its forge. A missing or unreadable workspace store means
no workspaces, not an error.

**Realizes.** F-ISSUE-2, F-ISSUE-7 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `resolve` → `Project` (root, key, name, backend, sdd, worktree, workspaces; `kinds`, `kind_for`, `declared_labels`) (`runtime/specitout/issues/project.py`) |
| P2 | provides: `parse_remote`, `detect_forge`, `forge_decision`, `gitea_hosts`, `load_workspaces` |
| U1 | uses A-ISSUE-4 — `git rev-parse` and `git config` through gitops |
| K1 | The project resolver MUST read the app's workspace store (`~/.claude/specitout-workspaces.json`) and never write it. |

---

#### A-ISSUE-7 — Work queue logic

Keeps the queue's rules in one module so the CLI, the HTTP API and the app agree.
The operations that write the queue (`queue_api.py`, part of A-ISSUE-2) apply these rules; this module stays free of I/O.

**Realizes.** F-ISSUE-5 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: queue vocabulary (`ACTIONS`, `STATES`, `ACTIVE`, `HELD`, `ACTION_OUTCOMES`, `ACTION_ROLE`) and the gate `check_action_allowed` (`runtime/specitout/issues/workqueue.py`) |
| P2 | provides: run ids (`new_run_id`, `unowned_run_id`, `run_pid`, `run_is_alive`), derived state (`is_stale`, `completed_by`, `issue_queue_state`, `report`) and ordering (`next_seq`, `dependency_order`, `first_unfinished`) |
| K1 | The work queue logic MUST be pure logic over a list of entries; reading and writing `queue.md` is A-ISSUE-4's, and mutation A-ISSUE-2's. |

---

#### A-ISSUE-8 — Forge clients

The only module that speaks HTTP to a forge. Exercised against a stub forge in the tests, not against live
servers.

**Realizes.** F-ISSUE-6 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `GitHub` and `Gitea` REST clients behind `ForgeClient` — list issues and comments, create, edit, set labels, add comments, list and create labels, label actor, token login, numbers taken (`runtime/specitout/issues/forge.py`) |
| P2 | provides: `embed_meta` and `strip_meta`, the hidden body block; `normalise_issue` and `normalise_comment` to the local field names |
| P3 | provides: `client_for(project)` |
| K1 | The forge clients MUST use the standard library's `urllib` only. |
| K2 | The forge clients MUST never read a token from sdd.json. |

---

#### A-ISSUE-9 — Two-way sync engine

Two-way reconciliation between the branch and a forge, run by `sio issues sync` and, for one issue, after
every client write.

**Realizes.** F-ISSUE-6 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `sync_issues` (phases fetch, merge, push, record), `reconcile`, `gate`, `Gatekeeper`, `merge_comments`, `prepare_write`, `mark_written`, `sync_lock`, `summarise` (`runtime/specitout/issues/sync.py`) |
| P2 | provides: metadata comments — `render_metadata`, `parse_metadata`, `MARKER` |
| U1 | uses A-ISSUE-8 — forge reads and writes |
| U2 | uses A-ISSUE-3 — the rules a forge change must pass |
| U3 | uses A-ISSUE-4 — locked merges and commits |
| D1 | owns: the `baseline`, `pending` and `conflicts` keys of a forge-backed issue file |
| K1 | Sync MUST make no network call while holding the store's write lock. |

---

#### A-ISSUE-10 — Forge choice and migration

Deciding where a project's issues live, and moving them there with their numbers.

**Realizes.** F-ISSUE-7 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `forge_status`, `migrate`, `create_repo`, `undecided`, `require_decided`, `forge_clis` (`runtime/specitout/issues/migrate.py`) |
| U1 | uses A-ISSUE-8 — numbers taken, creation |
| U2 | uses A-ISSUE-9 — baselines and the sync after migration |
| U3 | uses A-ISSUE-6 — remote detection |
| K1 | Forge choice and migration MUST write only the forge keys of sdd.json, read from disk. |
| K2 | Forge choice and migration MUST never choose a forge on its own: it reports and acts only on an explicit command. |

---

#### A-ISSUE-11 — Commit indicator

Derives an implementation issue's commits from the repository on every read.

**Realizes.** F-ISSUE-8 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `History` (one `git log` over the project's refs, `indicator`, `resolve`), `contradiction`, `matches_filter`, `FILTERS` (`runtime/specitout/issues/commits.py`) |
| K1 | The commit indicator MUST read git only and write nothing. |

---

#### A-ISSUE-12 — Issue HTTP server

Launched and supervised by the desktop app; standard library only (`http.server`).

**Realizes.** F-ISSUE-2 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: a GitHub-shaped loopback HTTP API, `python3 -m specitout.issues.server --port P --token-stdin` (`runtime/specitout/issues/server.py`) |
| U1 | uses A-ISSUE-2 — every route is one issue operation |
| K1 | The issue server MUST contain no issue logic. |
| K2 | The issue server MUST open one `Context`, and so one SQLite connection, per request. |

---

#### A-ISSUE-13 — Prototype issue shim

Lets a VibeItOut prototype (`kind: prototype`) use the SpecItOut issue client unchanged, as an
implementation project.

**Realizes.** F-ISSUE-2 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `VibeItOut/scripts/issues.py`, run by `vio` for every command that is not VibeItOut's own |
| U1 | uses A-ISSUE-6 — wraps `project.resolve` |
| U2 | uses A-ISSUE-1 — then runs `sio.main()` |
| K1 | The prototype shim MUST NOT edit the copied client; it only patches project resolution before importing `sio`. |

## Stored entities

#### M-ISSUE-1 — Issue file

One Markdown file per issue: front matter, then the body as reported. Example front matter of a local issue:
`id: 12`, `title: Export CSV`, `type: feature`, `state: open`, `labels: [ready]`, `spec-refs: [R-EXP-001]`.

| | Statement |
|---|---|
| F1 | id: integer · the issue number, also in the file name `issues/issue-NNNNN.md` |
| F2 | title: string · one line |
| F3 | type: enum · one of R-ISSUE-009.C1's types |
| F4 | state: enum · `open` or `closed`; state-reason: `completed`, `not_planned`, `reopened` or null |
| F5 | labels: list · the lifecycle label first, then topical labels |
| F6 | assignees: list · milestone: string or null · locked: boolean |
| F7 | priority: enum or null · `critical`, `high`, `medium`, `low` |
| F8 | depends-on: list · `<project>#<id>` references |
| F9 | spec-version: string or null · spec-refs: list · citations |
| F10 | links: list · `{rel, target}`; `implemented-by` targets a commit SHA, `promoted-from` a `note:<n>`, a `vault:` target a vault note |
| F11 | anchor: map · present only on an anchored issue (R-ISSUE-031) |
| F12 | created, modified, closed: UTC timestamps · created-by, closed-by: actor · modified-by: list of actors |
| F13 | forge, forge-number, forge-url · present on a forge-backed issue |
| F14 | baseline: map · pending: list · conflicts: map — written only by two-way sync and client writes on a forge-backed issue |
| R1 | comments: → M-ISSUE-2 (0..*) |
| R2 | depends-on: → M-ISSUE-1 (0..*), possibly in another project |
| I1 | The keys MUST be written in the order of F1 to F14, unknown keys after them. |
| I2 | An open issue MUST carry exactly one lifecycle label. |

---

#### M-ISSUE-2 — Comment file

One file per comment, so the thread is additive.

| | Statement |
|---|---|
| F1 | issue: integer · id: integer · the comment number, in `issues/issue-NNNNN-CC.md` |
| F2 | created, modified: UTC timestamps · created-by: actor · modified-by: list of actors |
| F3 | forge-id: string · the forge's comment id, once pushed |
| R1 | issue: → M-ISSUE-1 (1) |
| I1 | A comment file MUST never be overwritten by an addition; only a person's edit, sync's import of a forge edit, and sync's renumbering of an unpushed comment change one. |

---

#### M-ISSUE-3 — Work queue entry

An entry of `queue.md` (`version: 1`, `entries:` written one field per line), at the root of the `issues`
branch. Staleness and an issue's queue state are derived from it, never stored.

| | Statement |
|---|---|
| F1 | seq: integer · ascending, never reused |
| F2 | issue: integer · action: enum `review`, `implement`, `apply` |
| F3 | state: enum · `planned`, `waiting`, `in-progress`, `done`, `failed`, `cancelled` |
| F4 | run: string or empty · `<UTC>-<pid 6 hex><random 4 hex>` or `<UTC>-unowned-<random 8 hex>` |
| F5 | queued: UTC timestamp · queued-by: actor · started, finished: UTC timestamp or null |
| R1 | issue: → M-ISSUE-1 (1) |
| I1 | An issue MUST have at most one entry in `planned`, `waiting` or `in-progress`. |
| I2 | A planned entry MUST have no run. |

---

#### M-ISSUE-4 — Page note

A remark on a documentation page that is not an issue.

| | Statement |
|---|---|
| F1 | id: integer · in `notes/note-NNNNN.md` |
| F2 | page: string · the documentation page, relative |
| F3 | anchor: map · as R-ISSUE-031.C1 |
| F4 | promoted-to: integer or null · the issue it became |
| F5 | created: UTC timestamp · created-by: actor |
| R1 | promoted-to: → M-ISSUE-1 (0..1) |
| I1 | A note MUST be written once; `promoted-to` MUST be set at most once and is the only later change. |

---

#### M-ISSUE-5 — Project issue settings

The issue client's keys in a project's `.specitout/sdd.json`. The global configuration
`~/.claude/specitout.json` adds `issues.port` (4722), `issues.db`, `issues.worktrees`, `tokens.<backend>` and
`forges.gitea` (hosts, optionally with `apiBase`).

| | Statement |
|---|---|
| F1 | kind: string or list · `definition`, `design`, `specification`, `implementation` (`spec` read as `specification`); `prototype` for VibeItOut |
| F2 | project: string · the project's name (default: the folder name) |
| F3 | forge: enum · `none`, `github`, `gitea` (`gitlab` reported unsupported) |
| F4 | owner, repo: string · the forge repository |
| F5 | forgeChoice: enum · `declined` |
| F6 | labels: list · `{name, description}`, a local project's topical labels |
| F7 | github, gitea: map · `apiBase`, `tokenEnv`, `agentAccounts` |
| I1 | A token MUST never be stored in sdd.json. |

---

#### M-ISSUE-6 — Forge metadata

How fields with no forge-native place travel on GitHub and Gitea. Issues written before metadata comments
existed carry those fields in the hidden block, read until a metadata comment overrides them.

| | Statement |
|---|---|
| F1 | hidden block: map · `<!-- specitout: {"type", "actor", "anchor"} -->` at the end of a forge issue body, or `{"actor"}` on a forge comment |
| F2 | metadata comment: text · the marker line `**SpecItOut metadata** — written by sync, not discussion. …`, then a fenced `json` block with `priority`, `depends-on`, `spec-refs`, `spec-version`, `links`, `state-reason` |
| I1 | The hidden block of an issue body MUST never be rewritten after creation. |
| I2 | A metadata comment MUST NOT become a comment on the branch. |

## Decisions

#### ADR-ISSUE-1 — The issues branch is authoritative; the forge is synchronised with it

**Context.** Projects with and without a forge must work the same way, offline included, and the client's
gates must hold whatever page a person edits on.

**Decision.** One record, the branch; the forge is synchronised with it. An earlier decision in the
project's notes made the forge authoritative for forge projects; the built code supersedes it.

**Consequences.** Creation still needs the forge, which assigns the number. Sync is a three-way merge with a
baseline per issue.

| | Statement |
|---|---|
| D1 | The `issues` branch is the authoritative record for every backend, and a forge is kept in step with it by two-way sync. |
| O1 | rejected: the forge as the record, with the branch as a cache — a forge edit could then skip every client gate, and a forge outage would stop all writes. |
| C1 | Every write except creation lands on the branch first and may be pending (R-ISSUE-026). |
| C2 | Sync must check forge changes against the client's rules and refuse what fails (R-ISSUE-025). |

---

#### ADR-ISSUE-2 — The index is a rebuildable cache that never fails a write

**Context.** Agents need cheap summaries; a write must never be retried into a duplicate.

**Decision.** Branch first, index second, and the index can always be rebuilt with `sync --reindex`.

**Consequences.** Reads come from the index; a forge project's index is filled only by sync.

| | Statement |
|---|---|
| D1 | The SQLite index is a cache rebuildable from the branches, and a failure to update it never fails a committed write. |
| O1 | rejected: the database as a store — losing it would lose history, and the branch and the database could disagree. |
| C1 | A committed write whose index update fails marks the project for reindexing and reports the committed state (R-ISSUE-023.C8). |

---

#### ADR-ISSUE-3 — Queue state and staleness are derived, never stored

**Context.** Crashes must leave the queue readable as it stood, and two sessions must never work one issue.

**Decision.** Nothing is written when a run dies; staleness is computed from what was recorded.

**Consequences.** `cancel` always works, so an entry of unknown liveness is never stuck. Settling a gone run
whose issue already shows the outcome happens on read (R-ISSUE-018.C8).

| | Statement |
|---|---|
| D1 | An issue's queue state and an entry's staleness are derived on every read, never stored; liveness is read from the pid in the run id. |
| O1 | rejected: a heartbeat written by the run — a crashed run writes nothing, and the writes would churn the branch. |
| O2 | rejected: treating unknown liveness as dead — it would hand a live run's issue to a second agent. |
| C1 | A one-shot command mints an unowned run id, whose liveness reads unknown (`stale: null`). |
| C2 | A reused pid reads as alive, which keeps an entry locked until someone cancels it. |

---

#### ADR-ISSUE-4 — Migration keeps every number or refuses

**Context.** Issues and pull requests share one increasing number sequence on a forge.

**Decision.** Same numbers or nothing; a rerun resumes from what the forge already holds.

**Consequences.** Migrating into an existing repository with history is impossible; the developer migrates
into a new or emptied one.

| | Statement |
|---|---|
| D1 | Migrating a local store onto a forge keeps every issue number, or refuses and changes nothing. |
| O1 | rejected: renumbering issues on migration — every `#n` in commits, comments and documents would point at the wrong issue. |
| C1 | The target repository must have used no number, or only numbers this migration used, in order (R-ISSUE-028.C4). |

---

#### ADR-ISSUE-5 — Standard library only for the issue client

**Context.** The runtime ships inside the plugins and must run on a stock Python.

**Decision.** No third-party packages in the issue client.

**Consequences.** The forge clients are tested against stub servers; edge cases of real forge APIs are found
in use.

| | Statement |
|---|---|
| D1 | The issue client uses the Python standard library only: its own front-matter codec, `urllib` for forge REST, `sqlite3`, `http.server`. |
| O1 | rejected: PyYAML and an HTTP client library — dependencies the plugin would carry and keep current, for a format the client writes itself. |
| C1 | The front-matter codec reads only the YAML subset the client writes, plus modest hand-written variations. |

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.7.3 | 2026-12-16 | as built (#25): the facades api.py and query.py re-export public names and the private names callers reach, not every helper |
| 0.5.6 | 2026-12-14 | as built (#16): issue operations split across api.py, issue_write.py, queue_api.py, notes.py and _ctx.py; api re-exports every name |
| 0.2.0 | 2026-11-29 | Page created |
| 0.5.6 | 2026-12-14 | as built (#16): issue operations split across api.py, issue_write.py, queue_api.py, notes.py and _ctx.py; api re-exports every name |
| 0.2.0 | 2026-11-29 | Page created |
