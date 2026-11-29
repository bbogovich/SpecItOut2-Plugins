**Context.** Projects with and without a forge must work the same way, offline included, and the client's
gates must hold whatever page a person edits on.

**Decision.** One record, the branch; the forge is synchronised with it. An earlier decision in the
project's notes made the forge authoritative for forge projects; the built code supersedes it.

**Consequences.** Creation still needs the forge, which assigns the number. Sync is a three-way merge with a
baseline per issue.
