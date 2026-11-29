**Problem.** People like to work on the forge; agents need the client's rules and an offline record. A
forge-authoritative design would let a forge edit skip every gate.

**Change.** The branch stays authoritative (ADR-ISSUE-1). Sync is a three-way comparison per field against a
baseline stored in each issue file. Rules are checked on forge changes exactly as on client writes.

Migrated from F-FORG-1 of the earlier definition (SRC-18), for GitHub and Gitea only; its temporary offline
ids (G9), keychain credentials (G3) and rate-limit handling (G8) were not built. Also from R-ISSUE-006,
R-ISSUE-024 to R-ISSUE-026 of the earlier specification (SRC-17).
