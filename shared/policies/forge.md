# Forge: choosing and syncing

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
