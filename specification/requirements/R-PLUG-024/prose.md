OpenCode 2 names the edited file `path`, where OpenCode 1 named it `filePath`, and its `patch` tool carries only
the patch text. The adapter read `filePath` alone, so no edit reached the guard. The guard's own tests could not
see this, because they call `policy.py` directly; C6 tests the relay.

C4 makes the next renamed argument visible at once instead of silently turning the guard off.

OpenCode 2 runs plugins in a background service whose own folder is not the project's, so the adapter takes the
session's folder from the plugin context (C3). The same folder is used for shell commands and for recording a
policy load.
