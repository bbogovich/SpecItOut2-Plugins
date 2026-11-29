---
id: TC-3
title: Not a repository; plan note
verifies: [C2, C7]
---

`vio init --existing --dir <folder without .git>` exits 1 with "is not a git repository"; a dry run with `--existing` has the `existing` key and the current branch first in `branches`. No automated test yet.
