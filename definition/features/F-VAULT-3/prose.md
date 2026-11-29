**Problem.** A full-text hit list alone misses the context around a note; a whole-graph dump costs too many
tokens; an unscoped query matches daily logs and topic maps that answer nothing.

**Change.** One `context` call seeds from the best matches and walks their typed links one hop, scoped
before ranking. Retrieval is iterative: when the first answer is not enough, the agent expands from the notes
it judged relevant with the command the answer prints.

Migrated from R-VAULT-006 to R-VAULT-014, R-VAULT-020, R-VAULT-029, R-VAULT-031 and R-VAULT-032 of the earlier
specification (SRC-17).
