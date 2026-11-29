**Context.** The same steps (draft, record, release, file intake) were described in several skills, and agents
did them differently.

**Decision.** One script per family of steps (`lifecycle.py`, `stages.py`, `promote.py`, `templates.py`).

**Consequences.** Document extraction is done with `zipfile` and regular expressions; formats it cannot read are
kept as assets for the agent.
