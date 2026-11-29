**Problem.** Capture used to write whatever it was given: a mistyped link target, an untyped strong link, a
silently ignored `--keyword` flag or a second note restating the first all made the vault worse.

**Change.** Every write passes the same checks before it touches a file, and indexes what it wrote before it
returns, so the next query already sees it.

Migrated from F-KNOW-11 of the earlier definition (SRC-18): the duplicate check at capture (as built, by
embedding similarity) and provenance through `--source` and `--confidence`. Its content-hash refusal of exact
duplicates and the `derived_from` field are not built.
