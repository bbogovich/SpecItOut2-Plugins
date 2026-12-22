---
id: R-VAULT-022.CR-3
target: R-VAULT-022
kind: correction
version: 0.10.10
date: 2026-12-21
issue: "#41"
summary: "as built (#41): capture refuses missing keywords (memory and trouble too) and project-id keywords before the existence check; project from links needs a strict majority, projectInferred is {project, source, hint}; tags that are inventory ids are projects followed by the folder's; an inventory id change forces a full pass"
from: 9ccb7b34df9f
to: 6e6919742a62
---

## Clauses

@ C11 edit
~ Without a `projects:` or legacy `project:` value, the indexer MUST take as projects the note's tags that are inventory ids, [-before-]{+followed by+} the [-folder.-]{+folder's project.+}

## Files

```diff
--- a/TC-4.md
+++ b/TC-4.md
@@ -10,2 +10,4 @@
 `sio-legacy` as predecessor and `vibeitout` as related to `specitout`; ids `nowhere` carried by two notes only).
-C11–C13: to be written by #41 and #42 in `runtime/tests/`: a note tagged `mockitdown` without `projects:` is in `--project mockitdown`; `keywords backfill` on a fixture inbox proposes keywords and writes nothing, and `--apply` writes exactly the plan and skips a note changed since.
+C11: `runtime/tests/test_vault_capture_metadata.py` `CaptureMetadataTests.test_tags_that_are_inventory_ids_are_projects` (a note tagged
+`mockitdown` without `projects:` is in `--project mockitdown`; a note under `Memory/specitout/` tagged `hackcad` has both) and
+`test_an_inventory_change_rederives_projects_on_the_next_index`. C12–C13: to be written by #42 in `runtime/tests/`: `keywords backfill` on a fixture inbox proposes keywords and writes nothing, and `--apply` writes exactly the plan and skips a note changed since.
--- a/prose.md
+++ b/prose.md
@@ -12 +12,6 @@
 predecessors does not widen the scope without limit.
+
+As built (#41): a note's tags that are inventory ids count as its projects when it has no `projects:` or `project:`
+value, and the folder's project is kept after them, so a note under `Projects/BusyMind/` tagged `#specitout` belongs
+to both rather than losing its folder's project. A change to the inventory's ids makes the next whole-vault index a
+full pass (R-VAULT-005.C8), so unchanged notes pick up the new derivation.
```
