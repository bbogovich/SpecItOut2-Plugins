**Context.** Agents need cheap summaries; a write must never be retried into a duplicate.

**Decision.** Branch first, index second, and the index can always be rebuilt with `sync --reindex`.

**Consequences.** Reads come from the index; a forge project's index is filled only by sync.
