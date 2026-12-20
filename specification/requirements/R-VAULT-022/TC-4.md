---
id: TC-4
title: Followed projects, unregistered ids, tags and backfill
verifies: [C9, C10, C11, C12, C13]
---

To be written by #40, #41 and #42 in `runtime/tests/`: with `vibeitout` related to `specitout`, `--project specitout` returns a vibeitout note and `--project-strict` does not; `doctor` lists an id only notes carry; a note tagged `mockitdown` without `projects:` is in `--project mockitdown`; `keywords backfill` on a fixture inbox proposes keywords and writes nothing, and `--apply` writes exactly the plan and skips a note changed since.
