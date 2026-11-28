# Issues: the `sio` client

Issues live on the orphan `issues` branch and are written **only** by `sio`; never read or edit the
files. Every write names its actor in `SPECITOUT_ACTOR`: a subagent writes as `agent:<agent-name>`,
the main session as `agent:claude` (or the host's name), a person as `human:<alias>`.

- **Read**: `sio issues list|show|comments|queue`. Read summaries first; fetch a full thread
  (`sio issues show <id> --full`) only for the issue you are working on.
- **Write**: `create`, `comment`, `label`, `edit`, `close`, `reopen`. `--depends-on` replaces the
  whole list. What an agent may never write is the review policy's business.
- **The client enforces**: exactly one lifecycle label at a time; an implementation issue needs
  `--spec-ref` (a bug excepted); a bug reaches `diagnosed` only with spec references and an analysis
  comment.
- **Starting label**: the client picks it from the actor (`triage` for a person; an agent's issue awaits review). An
  agent filing an issue that is already complete (what to do, how to tell it is done, its
  spec refs) files it straight at `ready` with `--label ready`, which saves a review pass with nothing
  left to decide. `approved` is never set at creation.
- **Forge token**: the variable `tokenEnv` names (default `GITHUB_TOKEN`/`GITEA_TOKEN`), then
  `sio config --set-token`, then the signed-in `gh`/`gt` account (`gh auth token`, `gt auth token`).
- **Lifecycle labels**: `triage`, `ready`, `in-progress`, `implemented`, `in-review`, `approved`,
  `verified`, `applied`, plus `blocked`, `needs-clarification`, `feedback-provided`, `diagnosed`,
  `spec-gap`. `under-review` is retired. The order per issue kind is in `lifecycle`.
- **Closing**: the reasons are `completed` and `not_planned`, nothing else. An implementation issue is
  closed `completed` only by the developer's sign-off after `verified`; a definition or specification
  change issue is closed by `sio change apply`; in a VibeItOut prototype (`prototype` preset) the run closes its issues.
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

**Planning.** `sio plan` lists the open issues in waves by dependency and priority, with cycles and
cross-project waits; `queue-analyst` records priority and dependencies, and `sio issues enqueue` queues
the next wave.

**Ambiguity during work.** A requirement with two readings, or two sources that conflict: comment
naming both readings, finish the entry `failed`, and stop. The owner of the higher-precedence source
decides; never choose a reading yourself.

## Forge sync

When `.specitout/sdd.json` names a forge (`gitea`, `github`), the `issues` branch stays authoritative
and `sio issues sync --project <p>` keeps the forge in step both ways. Every write lands on the branch
first and is pushed at once; unreachable, it stays **pending** until the next sync. Creating an issue
needs the forge, so that the id is the forge's number.

- Sync before reading issues in bulk; a routine sync spends no agent tokens.
- Never work around `sio` on the forge: a forge change that breaks a client rule is refused by sync
  and undone.
- `sync.pending` has not reached the forge yet; `sync.conflicts` changed on both sides. Never resolve
  a conflict as a side effect of other work — that is `sdd-issue-sync`, and a body or `approved`
  conflict is the developer's.
- A failed sync: report `sio issues sync --status --project <p>`; local writes keep working.

## Choosing the forge

A local project (`forge: none`) whose origin remote is on GitHub or a known Gitea host (`forges.gitea`
in `~/.claude/specitout.json`) has an **undecided** forge until the developer chooses. `sio issues
create` then refuses (`forge_undecided`), and sync reports it. Never pick for them, and never edit
`forge` in sdd.json yourself.

- `sio issues forge --project <p>` shows the choice and what the remote points at.
- Ask the developer. **Move the issues there:** `sio issues migrate --to github|gitea` (dry run), then
  `--apply`. It needs a forge repository with no issues or pull requests, so every number stays the
  same. It refuses otherwise. A rerun resumes an interrupted migration. **Stay local:** `sio issues forge
  --decline`, recorded as `forgeChoice: declined`.
- Afterwards, commit `.specitout/sdd.json`. A migration that reports pending writes (a forge rate
  limit) finishes with another `sio issues sync`.
- **A new repository, no remote yet:** `sio issues forge` lists `can_create`, the accounts `gh` (GitHub)
  and `gt` (Gitea) are signed in to. Ask which forge and account, the owner, the repository name (default:
  the folder) and visibility (default: private). Then `sio issues forge --create github|gitea [--owner O]
  [--name N] [--public] [--host URL]` creates it, adds it as origin, pushes the current branch, and names
  the forge in sdd.json. Never create the repository unasked. With an empty `can_create` and no remote,
  say the project's issues stay local unless the developer adds a remote.
- Never create issues on the forge with `gh` or the web UI before migrating. They take the numbers
  the local issues need.
