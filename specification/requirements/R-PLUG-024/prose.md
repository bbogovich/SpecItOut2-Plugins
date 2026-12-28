OpenCode 2 names the edited file `path`, where OpenCode 1 named it `filePath`, and its `patch` tool carries only
the patch text. The adapter read `filePath` alone, so no edit reached the guard. The guard's own tests could not
see this, because they call `policy.py` directly; C6 tests the relay.

C4 makes the next renamed argument visible at once instead of silently turning the guard off.
