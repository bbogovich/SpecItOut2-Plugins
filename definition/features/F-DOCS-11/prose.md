**Problem.** An agent that needs one requirement should not load the specification's pages, nor switch
branches to read an implementation page.

**Change.** The `sio` client returns exactly the part asked for, as JSON.

Migrated from R-WS-007 (the `references` key) and R-DOC-012 (C2) of the earlier specification (SRC-17).
