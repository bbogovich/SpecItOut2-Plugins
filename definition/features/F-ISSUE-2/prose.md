**Problem.** If the app, the skills and the agents each talked to issues their own way, every rule (who may
approve, what an implementation issue must cite) would have to be implemented and kept in step several times.

**Change.** One client, one set of operations, two front ends: the `sio` command line and a GitHub-shaped
HTTP API that the app launches. Output is always JSON. A VibeItOut prototype reuses the client unchanged
through a small shim.

Migrated from R-ISSUE-002 and R-ISSUE-003 of the earlier specification (SRC-17).
