---
id: R-VAULT-022.CR-2
target: R-VAULT-022
kind: correction
version: 0.10.9
date: 2026-12-21
issue: "#40"
summary: "as built (#40): followed projects (one step, scope.projects/projects_followed), unregistered_projects in doctor, keyword-is-project warning and project handoff daily-log tests named"
from: b6a38e1032bd
to: 9ccb7b34df9f
---

## Clauses

@ C9 edit
~ The inventory MAY name, for a project, `predecessor` and `related` project ids (columns of its [-table);-]{+table, read by the header's names);+} `--project <id>` MUST then also keep seeds from those [-projects,-]{+projects (one step, not their own predecessors or related projects),+} list [-them-]{+the named projects in `scope.projects` and those followed+} in `scope.projects_followed`, and `--project-strict` MUST scope to the named projects alone.

## Files

```diff
--- a/TC-4.md
+++ b/TC-4.md
@@ -6,2 +6,6 @@
 
-To be written by #40, #41 and #42 in `runtime/tests/`: with `vibeitout` related to `specitout`, `--project specitout` returns a vibeitout note and `--project-strict` does not; `doctor` lists an id only notes carry; a note tagged `mockitdown` without `projects:` is in `--project mockitdown`; `keywords backfill` on a fixture inbox proposes keywords and writes nothing, and `--apply` writes exactly the plan and skips a note changed since.
+C9, C10: `runtime/tests/test_vault_project_scope.py` `FollowedProjectTests.test_project_follows_predecessor_and_related`,
+`test_project_strict_scopes_to_the_named_project_alone`, `test_a_project_without_followed_projects_has_none`,
+`test_listing_shows_predecessor_and_related` and `test_doctor_reports_unregistered_projects` (an inventory naming
+`sio-legacy` as predecessor and `vibeitout` as related to `specitout`; ids `nowhere` carried by two notes only).
+C11–C13: to be written by #41 and #42 in `runtime/tests/`: a note tagged `mockitdown` without `projects:` is in `--project mockitdown`; `keywords backfill` on a fixture inbox proposes keywords and writes nothing, and `--apply` writes exactly the plan and skips a note changed since.
--- a/prose.md
+++ b/prose.md
@@ -6 +6,7 @@
 Project scope missed a subject's core notes filed under a predecessor or related project (VP-37) or under an id the inventory does not register (VP-41); notes tagged with a project id were invisible to `--project` (VP-33). Inbox notes without keywords or projects drop out of every scoped query (VP-7, VP-40: a keyword-less QuickXplain note missed by `--keyword cad`); the backfill proposes, the developer reviews the plan, and only then is it applied.
+
+Followed projects are read from two optional columns of the inventory table, by their header names; for example
+`| id | name | aliases | description | predecessor | related |` with the row
+`| specitout | SpecItOut | sio-plugins | … | sio-legacy | vibeitout |` makes `--project specitout` also reach the
+notes of `sio-legacy` and `vibeitout`, reported in `scope.projects_followed`. Only one step is followed, so a chain of
+predecessors does not widen the scope without limit.
```
