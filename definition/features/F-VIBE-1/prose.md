**Problem.** A prototype built by agents needs its definition, specification and implementation notes
next to the code from the start, or they are never written. Setting up branches, worktrees, manifests and
session settings by hand is slow and error-prone.

**Change.** One command (or the `vibe-init` skill) makes the whole repository: code on `main`, documents on
an orphan `docs` branch checked out beside it, an empty `issues` branch, and the files a Claude Code session
needs. It shows the plan first and writes only on `--apply`.

Migrated from F-LIFE-3 of the earlier definition (SRC-18), checked against the code.
