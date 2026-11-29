**Problem.** With code on one branch and documents on another, it is easy to commit one and forget the
other, or to sweep up another session's half-done work.

**Change.** `vio commit` is the only way an issue lands. It commits the documents first, so the code
commit can name them (`Docs:`), refuses code with no document change unless told why, and commits only the
paths it is given when several sessions share the worktrees.
