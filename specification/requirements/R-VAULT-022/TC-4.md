---
id: TC-4
title: Followed projects, unregistered ids, tags and backfill
verifies: [C9, C10, C11, C12, C13]
---

C9, C10: `runtime/tests/test_vault_project_scope.py` `FollowedProjectTests.test_project_follows_predecessor_and_related`,
`test_project_strict_scopes_to_the_named_project_alone`, `test_a_project_without_followed_projects_has_none`,
`test_listing_shows_predecessor_and_related` and `test_doctor_reports_unregistered_projects` (an inventory naming
`sio-legacy` as predecessor and `vibeitout` as related to `specitout`; ids `nowhere` carried by two notes only).
C11: `runtime/tests/test_vault_capture_metadata.py` `CaptureMetadataTests.test_tags_that_are_inventory_ids_are_projects` (a note tagged
`mockitdown` without `projects:` is in `--project mockitdown`; a note under `Memory/specitout/` tagged `hackcad` has both) and
`test_an_inventory_change_rederives_projects_on_the_next_index`. C12–C13: to be written by #42 in `runtime/tests/`: `keywords backfill` on a fixture inbox proposes keywords and writes nothing, and `--apply` writes exactly the plan and skips a note changed since.
