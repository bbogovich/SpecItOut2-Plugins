The queue is on the branch, not in the index, so rebuilding the index cannot lose queued work, and a crash
leaves it exactly as it stood. The run id carries its owner's pid so that liveness can be read without a
heartbeat (ADR-ISSUE-3); a one-shot `sio issues enqueue` names no owner, because its pid is gone the moment
it returns.

Migrated from R-ISSUE-015 of the earlier specification (SRC-17); the `research` action was not built.
