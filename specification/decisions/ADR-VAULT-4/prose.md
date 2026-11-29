**Context.** Feedback is only useful accumulated over weeks; the index is disposable and the event logs are
kept for seven days.

**Decision.** A separate query-log database.

**Consequences.** Analyses read the query log; curation still reads the event logs for how notes were reached.
