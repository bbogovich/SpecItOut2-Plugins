**Context.** The earlier specification required query-coverage ranking; a measurement on questions written by a
local model, not by whoever tuned the ranking, favoured bm25.

**Decision.** bm25, all terms before any term.

**Consequences.** The coverage score stays available for measurement and its tests still run.
