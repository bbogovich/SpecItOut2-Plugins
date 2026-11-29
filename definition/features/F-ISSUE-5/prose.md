**Problem.** A session that crashes in the middle of work, or two sessions picking the same issue, are the
expensive failures of agent work: lost progress, or conflicting changes to one issue.

**Change.** The queue is a file on the `issues` branch, written only by the client. Entries carry a run id
from which liveness can be read without a heartbeat; the run holding an issue is the only one that may
change it; outcome labels close the loop.

Migrated from R-ISSUE-015 to R-ISSUE-018 and R-ISSUE-030 of the earlier specification (SRC-17).
