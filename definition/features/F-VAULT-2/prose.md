**Problem.** A folder of notes is readable but not queryable; a database is queryable but not editable by a
person or an editor such as Obsidian.

**Change.** The notes stay the only source of truth. The index is a derived cache: nodes, typed weighted
edges, tags, keywords, projects, full text and chunk vectors, rebuilt from the files whenever needed. The
vocabulary is closed, so every edge has a meaning expansion can weigh.

Migrated in part from F-KNOW-4 of the earlier definition (SRC-18): knowledge in plain Markdown, the standard
library only. Its other clauses (a separate open-source project, a resolver extension point) are not built.
