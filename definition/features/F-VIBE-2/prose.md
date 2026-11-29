**Problem.** Many prototypes start before anyone sets up a process. Re-creating the repository would lose
its history and its files.

**Change.** `--existing` runs the same initialization on the repository in place: nothing of the developer's
is overwritten, only the prototype's own files are added in one commit, and the documents go on a new `docs`
branch beside it. This repository was adopted this way.
