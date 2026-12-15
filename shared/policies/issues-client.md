# Issues: the `sio` client

Issues live on the orphan `issues` branch and are written **only** by `sio`; never read or edit the
files. Every write names its actor in `SPECITOUT_ACTOR`: a subagent writes as `agent:<agent-name>`,
the main session as `agent:claude` (or the host's name), a person as `human:<alias>`.

- **Read**: `sio issues list|show|comments|queue`. Read summaries first; fetch a full thread
  (`sio issues show <id> --full`) only for the issue you are working on.
- **Write**: `create`, `comment`, `label`, `edit`, `close`, `reopen`. `--depends-on` replaces the
  whole list.
<!-- only: specitout -->
  What an agent may never write is the review policy's business.
<!-- /only -->
- **The client enforces**: exactly one lifecycle label at a time; an implementation issue needs
  `--spec-ref` (a bug excepted); a bug reaches `diagnosed` only with spec references and an analysis
  comment.
- **Starting label**: every issue opens at `triage`, whoever files it.
<!-- only: specitout -->
  In an implementation project an agent's `implemented-by` link opens it at `implemented`.
<!-- /only -->
  An agent filing an issue that is already complete (what to do, how to tell it is done, its
  spec refs) files it straight at `ready` with `--label ready`, which saves a review pass with nothing
  left to decide. `approved` is never set at creation.
- **Forge token**: the variable `tokenEnv` names (default `GITHUB_TOKEN`/`GITEA_TOKEN`), then
  `sio config --set-token`, then the signed-in `gh`/`gt` account (`gh auth token`, `gt auth token`).
- **Lifecycle labels**: `triage`, `ready`, `in-progress`,
<!-- only: specitout -->
  `implemented`, `in-review`, `approved`, `verified`, `applied`, plus `blocked`, `needs-clarification`,
  `feedback-provided`, `diagnosed`, `spec-gap`. `under-review` is no longer set at creation but stays valid on
  issues that carry it. The order per issue kind is in `lifecycle`.
<!-- /only -->
<!-- only: vibeitout -->
  `blocked`, `needs-clarification` and `feedback-provided`; a prototype uses no other (policy `vibe-flow`).
<!-- /only -->
- **Closing**: the reasons are `completed` and `not_planned`, nothing else.
<!-- only: specitout -->
  An implementation issue is closed `completed` only by the developer's sign-off after `verified`; a
  definition or specification change issue is closed by `sio change apply`.
<!-- /only -->
<!-- only: vibeitout -->
  The run closes its issues, `completed`, once its floors hold.
<!-- /only -->
- spec-refs use the citation grammar (`conventions`), never paths.

## The queue and run ownership

A run holds its entries: `sio issues start <id> --run <run>` when it begins an issue,
`sio issues finish <id> --run <run> --result done|failed [--outcome <label>]` when it is done with it,
and it releases everything it still holds before it ends, failure included.

An issue with an active entry is locked against `edit`, `label`, `close` and `reopen` from everyone but
the holding run; `sio issues queue --project <p> --state active` shows what is held. If your hand-off
names a run, you are that run: pass `--run <run>` on your own writes. Take the run id from the
hand-off, never from `$SPECITOUT_RUN` — one session may serve several runs. On an issue another run
holds, comment only (comments are never locked) and report the write you could not make; never cancel
another run's entry to get past the lock.

**Planning.**
<!-- only: specitout -->
`sio plan` lists the open issues in waves by dependency and priority, with cycles and
cross-project waits; `queue-analyst` records priority and dependencies, and `sio issues enqueue` queues
the next wave.
<!-- /only -->
<!-- only: vibeitout -->
`sio issues enqueue <ids…> --action implement --plan` queues work in dependency order (`vio-docs order`); the run (policy `vibe-queue`) starts it.
<!-- /only -->

**Ambiguity during work.** A requirement with two readings, or two sources that conflict: comment
naming both readings, finish the entry `failed`, and stop. The owner of the higher-precedence source
decides; never choose a reading yourself.

## Forge

Choosing, migrating and syncing a forge (`issues migrate|forge|sync`): policy `forge`.
