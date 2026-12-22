---
id: R-VAULT-005.CR-2
target: R-VAULT-005
kind: correction
version: 0.10.10
date: 2026-12-21
issue: "#41"
summary: "as built (#41): capture refuses missing keywords (memory and trouble too) and project-id keywords before the existence check; project from links needs a strict majority, projectInferred is {project, source, hint}; tags that are inventory ids are projects followed by the folder's; an inventory id change forces a full pass"
from: b055d2d6384c
to: 85c74bab5e5d
---

## Clauses

@ C8 edit
~ A whole-vault index MUST run as a full pass when the index has not yet derived keywords from vocabulary tags, [-and -]when the enrichment key file in use differs from the one the index [-recorded.-]{+recorded, and when the inventory's project ids differ from those the index last derived projects with (R-VAULT-022.C11).+}

## Files

```diff
--- a/TC-4.md
+++ b/TC-4.md
@@ -8,3 +8,4 @@
 `TestEnrich.test_whole_vault_index_with_keys_records_them_and_chunks_carry_them`; `runtime/tests/test_vault_projects.py`
-`ProjectTests.test_migration_fills_projects_for_an_older_index`. The `maxFtsBytes` cut has no test: a note of
+`ProjectTests.test_migration_fills_projects_for_an_older_index`. The inventory trigger of C8: `runtime/tests/test_vault_capture_metadata.py`
+`CaptureMetadataTests.test_an_inventory_change_rederives_projects_on_the_next_index`. The `maxFtsBytes` cut has no test: a note of
 600 KiB whose last word is unique is not found by `search` on that word. No automated test yet. for C10.
```
