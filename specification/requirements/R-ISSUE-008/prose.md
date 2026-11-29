The gates live in the client, so the CLI, the HTTP API and a forge edit (R-ISSUE-025.C5) all meet them.
An agent's issue waits for a person at `under-review`; an agent that files a complete issue (what to do, how
to tell it is done, its spec references) may file it at `ready` instead, which saves a review pass with
nothing to decide. To accept an `under-review` implementation issue, a person moves it to `ready`:
`approved` there means only a change signed off after `in-review`.

Migrated from R-ISSUE-008 of the earlier specification (SRC-17). As built, an agent's issue opens at
`under-review`, not `ready` as the earlier item said; its `spike` rule was not built.
