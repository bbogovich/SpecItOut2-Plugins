**Problem.** A long queue of agent work runs across many sessions. The developer needs to start and
stop it at will, and a closed terminal must not lose what was in flight.

**Change.** A small run state (M-VIBE-1) records playing, pausing, stopped or interrupted; the queue
itself lives in the issue client. `vio run next` is asked between issues and decides what comes next. Each
issue runs in a clean agent context, so one failure stays with its issue.

Migrated from F-LIFE-3 of the earlier definition (SRC-18), checked against the code.
