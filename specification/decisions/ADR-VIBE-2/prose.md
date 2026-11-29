**Context.** The issue's code and documents must be traceable to each other and to the issue.

**Decision.** Documents first, code second, linked by trailers.

**Consequences.** If the code commit itself fails after the docs commit, the docs commit stands alone; a retry
with the same issue commits the code.
