---
title: "Issue client"
impl_version: 0.1.0
status: draft
updated: 2026-12-16
page_id: IMPL.ISSUE
---

# Issue client

Realizes **A-ISSUE-1** to **A-ISSUE-13** and the entities **M-ISSUE-1** to **M-ISSUE-6**; implements
R-ISSUE-001 – R-ISSUE-032 (see the specification page *Issue client*). Decisions: ADR-ISSUE-1 to ADR-ISSUE-5.

## Modules

| Module | Element | Responsibility |
|---|---|---|
| `runtime/specitout/sio.py` | A-ISSUE-1 | argparse tree (`_Parser.error` raises `UsageError`), `run(argv) -> (code, dict)`, `main` emits one JSON document |
| `runtime/specitout/issues/api.py` | A-ISSUE-2 | the import point (274 lines) for every operation: reads (`list_issues`, `show`, `comments`, `labels`), label provisioning, `sync`, `sync_status`, and re-exports of every public name in the four modules below, `store.py`'s `Doc`, `LocalStore`, `comment_filename`, `note_filename` and `read_doc`, and the one private name a test reaches, `_mutate_local` (`api.<name>` is unchanged for `sio.py`, `server.py`, `migrate.py` and the tests). The helpers the modules share (`_commit_msg`, `_queue_guard`, `_push_issue`, `_settle`, `SETTLE_ACTOR` and the other 19 private names) are not re-exported; `api.py` imports the five it uses itself |
| `runtime/specitout/issues/_ctx.py` | A-ISSUE-2 | (211 lines) `Context` (config, one SQLite connection, `project()`, `store()`), commit-message builders, `_reindex_one`, `_ensure_indexed`, `_queue_entries`, `_queue_guard`; imports none of the other four |
| `runtime/specitout/issues/issue_write.py` | A-ISSUE-2 | (439 lines) `create`, `comment`, `label`, `edit`, `edit_comment`, `close`, `reopen`; `_mutate_local`, `_push_issue`, `_finish_on_outcome` |
| `runtime/specitout/issues/queue_api.py` | A-ISSUE-2 | (455 lines) `queue`, `queue_check`, `enqueue`, `dispatch`, `queue_start`, `queue_finish`, `cancel`, `resume`; `_settle`, `_move_entry` |
| `runtime/specitout/issues/design_gate.py` | A-ISSUE-2 | (181 lines) the design gate (R-ISSUE-032): `DesignGate` finds the design tier through the manifest's `tiers` (plain JSON), imports the documents library (`lib/sio_tiers.py`, `sio_mockups.py`, `sio_items.py`) only once a pack is named, and answers `missing(issue, spec_refs)`; `check_ready` and `refuse` raise `Refused` (an `IssueError` with `details`); any failure to read the documents becomes `design_gate: unavailable: <reason>` and refuses nothing |
| `runtime/specitout/issues/notes.py` | A-ISSUE-2 | (141 lines) `notes_list`, `notes_add`, `notes_edit`, `notes_promote` |
| `runtime/specitout/issues/model.py` | A-ISSUE-3 | vocabulary and rules; `IssueError` |
| `runtime/specitout/issues/store.py` | A-ISSUE-4 | `LocalStore`: files, `locked()` (fcntl), `_atomic_write`, one commit per write |
| `runtime/specitout/issues/gitops.py` | A-ISSUE-4 | `ensure_branch` (plumbing orphan), `ensure_worktree`, `commit` |
| `runtime/specitout/issues/frontmatter.py` | A-ISSUE-4 | `split`, `parse` (values + raw lines), `render`; `_Unparsed` keeps unknown values verbatim |
| `runtime/specitout/issues/index.py` | A-ISSUE-5 | schema, `ADDED_COLUMNS` migration, `reindex_project`, `query`, sync status |
| `runtime/specitout/issues/project.py` | A-ISSUE-6 | `resolve`, `Project.kinds`, remote parsing, forge decision |
| `runtime/specitout/issues/workqueue.py` | A-ISSUE-7 | queue vocabulary, gates, run ids, staleness, ordering |
| `runtime/specitout/issues/forge.py` | A-ISSUE-8 | `GitHub`, `Gitea` over `urllib`; token lookup; hidden block |
| `runtime/specitout/issues/sync.py` | A-ISSUE-9 | three-way reconcile, gates on forge changes, metadata comments |
| `runtime/specitout/issues/migrate.py` | A-ISSUE-10 | `forge_status`, `migrate`, `create_repo` |
| `runtime/specitout/issues/commits.py` | A-ISSUE-11 | `History`, `contradiction` |
| `runtime/specitout/issues/server.py` | A-ISSUE-12 | `ThreadingHTTPServer` on 127.0.0.1, security checks, routing |
| `VibeItOut/scripts/issues.py` | A-ISSUE-13 | patches `project.resolve` (prototype → implementation), then `sio.main()` |

The policy agents follow is `shared/policies/issues-client.md` (`vio-policy need issues-client`).

## Key functions

| Function | Notes |
|---|---|
| `issue_write.create` | `milestone` (R-ISSUE-008.C12); validates actor, title, type for kind; `migrate.require_decided`; spec refs (R-ISSUE-008.C2); `starting_label`, then an optional move to a given label; on a forge `client.create_issue` first, then the file with a baseline and `mark_written`, then `_push_issue` |
| `issue_write._mutate_local` | the write template: lock → read → `sync.prepare_write` → change → `modified`/`modified-by` → `mark_written` → commit → `_reindex_one` → optional `after` (outcome finish) → unlock → push |
| `design_gate.check_ready` / `DesignGate.missing` | R-ISSUE-032: `issue_write.create` (final label `ready`, implementation type), `issue_write.label` (`--set ready`, not for the run holding the issue's entry, not on an issue already `ready`) and `queue_api.enqueue` (`implement`, every issue checked, one refusal listing all); `queue_start`, `queue_finish`, `dispatch`, `cancel` never ask it; `server._patch` carries a `design_gate` note into its response |
| `_ctx._queue_guard` | R-ISSUE-017.C1; called by `label`, `edit`, `close`, `reopen` |
| `issue_write._finish_on_outcome` | R-ISSUE-018.C5, under the label write's lock |
| `queue_api._settle` | R-ISSUE-018.C8, on `queue` and `resume` |
| `issue_write.comment` | new comment file; then `feedback-provided` as a second commit (R-ISSUE-011) |
| `issue_write._push_issue` | after a write on a forge project: `sync_lock(timeout=5)`, `get_issue`, `sync_issues` for that one issue; never raises |
| `model.check_lifecycle_transition` | human-only `approved`, implementation `approved` only from `in-review`, `implemented` needs a link, after-approval labels for agents |
| `workqueue.run_is_alive` | `os.kill(pid, 0)`: gone → False, permission error → True, no pid → None |
| `sync.reconcile` | phase A per issue: adopt (no baseline) or compare each of `SYNC_FIELDS` against the baseline; candidates go through `gate` |
| `sync.execute` / `sync.record` | phases B and C: PATCH, labels, one metadata comment, unpushed comments; then move the baseline and stamp `forge-id` |
| `migrate._resume_point` | how many forge numbers this migration already used, or the refusal |
| `commits.History.__init__` | one `git log --exclude=issues --branches --exclude=*/issues --remotes --tags` |

## Data flow

```mermaid
flowchart LR
  CLI["sio / vio (A-ISSUE-1, A-ISSUE-13)"] --> API["issue operations (A-ISSUE-2)"]
  HTTP["HTTP server (A-ISSUE-12)"] --> API
  API --> MODEL["rules (A-ISSUE-3)"]
  API -->|"lock, write, commit"| STORE["issues branch worktree (A-ISSUE-4)"]
  API -->|"reindex one issue"| IDX[("issues.sqlite (A-ISSUE-5)")]
  API -->|"push after write"| SYNC["sync engine (A-ISSUE-9)"]
  SYNC --> FORGE["GitHub / Gitea REST (A-ISSUE-8)"]
  SYNC --> STORE
  API -->|"reads"| IDX
  API --> COMMITS["commit indicator (A-ISSUE-11)"] --> GIT[("project git history")]
```

A read never touches the network: it is answered from the index (R-ISSUE-023). A write on a forge project
commits locally, then pushes that one issue; a failed push leaves `pending` on the issue file
(R-ISSUE-026).

## Configuration

- `~/.claude/specitout.json` (`runtime/specitout/config.py`): `issues.port` (4722), `issues.db`
  (`~/.claude/specitout/issues.sqlite`), `issues.worktrees` (`~/.claude/specitout/worktrees`),
  `tokens.github|gitea`, `forges.gitea`.
- `.specitout/sdd.json`: `kind`, `project`, `forge`, `owner`, `repo`, `forgeChoice`, `labels`,
  `github`/`gitea` (`apiBase`, `tokenEnv`, `agentAccounts`) (M-ISSUE-5).
- Environment: `SPECITOUT_ACTOR`, `SPECITOUT_RUN`, `SPECITOUT_LOCK_TIMEOUT` (10 s), `SPECITOUT_NO_CLI_TOKEN`,
  `SIO_PRETTY`, `GITHUB_TOKEN`/`GITEA_TOKEN` (or the `tokenEnv` name).

## Files written

| Where | What |
|---|---|
| `issues` branch: `issues/issue-NNNNN.md`, `issues/issue-NNNNN-CC.md` | issues and comments (M-ISSUE-1, M-ISSUE-2) |
| `issues` branch: `queue.md`, `notes/note-NNNNN.md` | the work queue, page notes (M-ISSUE-3, M-ISSUE-4) |
| `<worktrees>/<slug>-<hash>`, `.lock`, `.sync.lock` | the worktree and its two locks |
| `issues.db` | the index |
| `.specitout/sdd.json` | only by `forge --decline`, `migrate --apply`, `forge --create` (forge keys only) |
| `~/.claude/specitout.json` | only by `sio config --set-token` (mode 0600) |

## Error handling

`IssueError` is a refusal (exit 1, HTTP 422); `UsageError` an argument error (exit 2); any other exception
exits 1 with `TypeName: message` (HTTP 500 `internal error`). After a committed write, index and push
failures are reported on standard error or in `sync`, never as the command's failure (ADR-ISSUE-2).
Cancellation and settle-on-read comment after committing the queue, and report comment failures instead of
raising.

## Tests

`runtime/tests/test_issues_local.py` (store, enforcement, CLI contract), `test_issues_spec14.py` (kinds,
labels, feedback, anchors, notes), `test_issues_spec22.py` (starting labels, `approved`, `implemented`, `create --milestone`),
`test_issues_spec124.py` (unsupported backend, settle on read, commit indicator, notes on implementation
sites), `test_issues_priority.py`, `test_issues_tiers.py`, `test_issues_queue.py`, `test_issues_planned.py`,
`test_issues_forge.py` (GitHub and Gitea against a stub forge), `test_issues_sync.py`,
`test_issues_migrate.py`, `test_issues_server.py`; the shim through `vio` in
`VibeItOut/tests/test_vibe.py` (`test_03_issues_and_run_control`).

## Known debt

- The forge clients and sync are exercised only against a stub forge (`UNVERIFIED AGAINST REAL SERVERS` in
  `forge.py` and `sync.py`); there is no rate-limit or `Retry-After` handling beyond a 1 s pause between
  migration creations on GitHub.
- `under-review` is no longer set at creation (`model.starting_label` gives `triage`, or `implemented` for an agent's
  `implemented-by` link) but stays a valid label, a review outcome in `workqueue`, and collected by `sdd-review-issues`.
- `workqueue.ACTION_OUTCOMES` and `LATER` carry a `verify` action that `ACTIONS` does not offer.
- The HTTP API's `POST /issues` and `PATCH /issues/{n}` do not pass `priority` or `depends_on`, and
  `GET /issues` ignores the `priority` and `sync` filters the CLI has.
- `queue_api.queue_finish` checks `--outcome` against `--result done` twice.
- Code comments cite requirement numbers of the earlier specification; the numbers kept here match where
  the subject is the same; R-ISSUE-020 and R-ISSUE-022 (cited in comments) are folded into R-ISSUE-008 and
  R-ISSUE-001, and R-ISSUE-019 (cited in `workqueue.py`) is the management app's.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
| 0.0.7 | 2026-12-14 | Starting label and `create --milestone` as built (#9) |
| 0.0.13 | 2026-12-14 | `api.py` split into `_ctx`, `issue_write`, `queue_api` and `notes`; `api` re-exports every name (#16) |
| 0.0.17 | 2026-12-16 | `api` re-exports the public names and `_mutate_local`, not the 24 private names nobody reached (#25) |
