---
id: R-VAULT-022
title: "Projects: inventory, scope, inference and backfill"
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 22
source: [F-VAULT-7]
constrained_by: [A-VAULT-2, A-VAULT-4]
reverse_engineered: true
hash: 1717f2fa2922
---

C1: The indexer MUST take a note's projects, as slugs, from its `projects:` list, else its legacy `project:` value, else the folder it is filed under (`<projectsDir>/<X>/…` or `<memoryDir>/<x>/…`), and store them in the `projects` table and in `nodes.projects`.
C2: The project inventory MUST be the table `| id | name | aliases | description |` in `<projectsDir>/projects.md` (default `Projects/projects.md`), whose ids, names and aliases each resolve to the id.
C3: The working directory's project MUST be found by walking up from `CLAUDE_PROJECT_DIR` (or the current directory) toward the home folder, matching at each folder its `.specitout/sdd.json` project name and the folder name, each with and without a `-Specification`, `-Definition` or `-Prototype` suffix, against the inventory; a repository folder that matches nothing MUST be reported as unmatched.
C4: `sio-vault projects` MUST list the inventory with each project's note count, the ids notes carry that it does not define (`unregistered`), and a hint when the inventory is missing or incomplete.
C5: `sio-vault projects backfill [--out FILE]` MUST write no note and return, for every note whose `projects:` would change, the proposed ids and the reasons (writing the plan to `FILE` when given).
C6: `sio-vault projects backfill --apply FILE` MUST write `projects:` from the reviewed plan, drop the legacy `project:` unless an entry sets `dropLegacy` false, skip missing, read-only, unchanged and front-matter-less notes with the reason, and re-index what it wrote.
C7: `sio-vault doctor` MUST count and sample the inbox notes without a project.
C8: An index from before the `projects` column MUST have its projects derived once from the stored `project` value and folder, so unchanged notes need no re-index.
<!-- file: TC-1.md -->
---
id: TC-1
title: Index and inventory
verifies: [C1, C2, C8]
---

`runtime/tests/test_vault_projects.py` `ProjectTests.test_index_reads_list_legacy_field_and_folder` and
`test_migration_fills_projects_for_an_older_index`; `runtime/tests/test_vault_assessment_2026_11_25.py`
`ScopeTests.test_alias_scopes_as_its_project`.
<!-- file: TC-2.md -->
---
id: TC-2
title: Inference
verifies: [C3]
---

`runtime/tests/test_vault_projects.py` `ProjectTests.test_capture_infers_the_project_from_the_working_directory` and
`test_capture_in_an_unlisted_repo_warns`.
<!-- file: TC-3.md -->
---
id: TC-3
title: Listing, backfill and doctor
verifies: [C4, C5, C6, C7]
---

`runtime/tests/test_vault_projects.py` `ProjectTests.test_listing_counts_and_unregistered`, `test_backfill_plan_then_apply`
and `test_doctor_lists_inbox_notes_without_project`.
<!-- file: prose.md -->
A project is ownership, not a topic: kept apart from keywords, it scopes project work without crowding topic
queries. Inferring it at capture time keeps new notes in reach of `--project` scopes.

New in this specification.
