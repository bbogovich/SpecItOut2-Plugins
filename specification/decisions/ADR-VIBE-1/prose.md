**Context.** Agents write documents continuously while building; the code history should stay readable
and the documents should travel with the repository.

**Decision.** One repository, two unrelated histories, both checked out at once.

**Consequences.** The pairing is fragile if the worktree is removed; `vio commit` names the command to restore
it.
