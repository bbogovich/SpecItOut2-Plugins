**Problem.** An agent should not need to know which script implements which verb.

**Change.** `bin/vio` is a thin shell dispatcher; every verb answers in JSON with predictable exit codes, so
skills and agents can parse results without guessing.
