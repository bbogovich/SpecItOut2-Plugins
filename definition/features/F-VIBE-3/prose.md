**Problem.** Code written straight from a chat prompt leaves no record of what was asked, and nothing
orders the work.

**Change.** Every prompt goes through `vibe-change`: define, design, specify, then file and queue issues
that quote the prompt. Larger inputs (proposals, notes, a codebase to port) go through `vibe-plan`, whose
planner proposes stages for the developer to confirm. Building is left to the queue (F-VIBE-4).

Migrated from F-LIFE-3 of the earlier definition (SRC-18), checked against the code.
