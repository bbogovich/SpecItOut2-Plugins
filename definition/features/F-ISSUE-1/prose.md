**Problem.** Issues kept only on a forge are lost with the forge, cannot be read offline, and are invisible to
a project that has no forge at all. Issues kept as files in the code tree pollute the code history.

**Change.** The client stores issues as small Markdown files on an orphan `issues` branch, worked through a
worktree of its own, one commit per change. A local project is complete with that; a forge project
synchronises it (F-ISSUE-6). The database the client also keeps is only an index and can be rebuilt.

Migrated from R-ISSUE-004 of the earlier specification (SRC-17); the earlier F-FORG-1 (SRC-18) is partly
carried by F-ISSUE-6 and F-ISSUE-7.
