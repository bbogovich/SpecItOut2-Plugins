**Context.** Crashes must leave the queue readable as it stood, and two sessions must never work one issue.

**Decision.** Nothing is written when a run dies; staleness is computed from what was recorded.

**Consequences.** `cancel` always works, so an entry of unknown liveness is never stuck. Settling a gone run
whose issue already shows the outcome happens on read (R-ISSUE-018.C8).
