A project is ownership, not a topic: kept apart from keywords, it scopes project work without crowding topic
queries. Inferring it at capture time keeps new notes in reach of `--project` scopes.

New in this specification.

Project scope missed a subject's core notes filed under a predecessor or related project (VP-37) or under an id the inventory does not register (VP-41); notes tagged with a project id were invisible to `--project` (VP-33). Inbox notes without keywords or projects drop out of every scoped query (VP-7, VP-40: a keyword-less QuickXplain note missed by `--keyword cad`); the backfill proposes, the developer reviews the plan, and only then is it applied.

Followed projects are read from two optional columns of the inventory table, by their header names; for example
`| id | name | aliases | description | predecessor | related |` with the row
`| specitout | SpecItOut | sio-plugins | … | sio-legacy | vibeitout |` makes `--project specitout` also reach the
notes of `sio-legacy` and `vibeitout`, reported in `scope.projects_followed`. Only one step is followed, so a chain of
predecessors does not widen the scope without limit.

As built (#41): a note's tags that are inventory ids count as its projects when it has no `projects:` or `project:`
value, and the folder's project is kept after them, so a note under `Projects/BusyMind/` tagged `#specitout` belongs
to both rather than losing its folder's project. A change to the inventory's ids makes the next whole-vault index a
full pass (R-VAULT-005.C8), so unchanged notes pick up the new derivation.
