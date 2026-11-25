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
