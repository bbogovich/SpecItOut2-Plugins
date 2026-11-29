**Problem.** The queue analyst and the developer order work by urgency and dependency, and an agent that has
to open every issue file to find the relevant ones spends its context on reading.

**Change.** Priority and `depends-on` are issue fields, dependencies are indexed relations, and every read
is served from the index as compact summaries.

Migrated from R-ISSUE-010 and R-ISSUE-012 of the earlier specification (SRC-17).
