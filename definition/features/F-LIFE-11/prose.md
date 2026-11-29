**Problem.** Publishing built HTML by hand put site output on source branches.

**Change.** `publish_pages.sh` builds with Zensical (or MkDocs) and force-pushes the result to the pages branch.

Migrated from R-INIT-015 of the earlier specification (SRC-17): the branch names hold, but the branch is created
at the first publish, not at init.
