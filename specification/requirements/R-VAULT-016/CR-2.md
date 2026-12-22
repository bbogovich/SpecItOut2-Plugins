---
id: R-VAULT-016.CR-2
target: R-VAULT-016
kind: correction
version: 0.10.10
date: 2026-12-21
issue: "#41"
summary: "as built (#41): capture refuses missing keywords (memory and trouble too) and project-id keywords before the existence check; project from links needs a strict majority, projectInferred is {project, source, hint}; tags that are inventory ids are projects followed by the folder's; an inventory id change forces a full pass"
from: 7acb0984f965
to: 22d4087d87e0
---

## Clauses

@ C7 edit
~ Capture MUST NOT infer keywords from the text: without `--keywords`, the tags that `KEYWORDS.md` declares MUST stand in and be reported in `keywordsDerived`; a [-capture-]{+capture, `memory` or `trouble`+} that would be left without keywords, and a `--keywords` value that is an inventory project id, MUST be refused with exit 2 before anything is written, the latter naming `--project <id>`.
@ C8 edit
~ Without `--project`, capture MUST take the project {+that more than half of +}its `--link` targets carry {+(none +}when [-one-]{+two+} [-project-]{+projects+} [-is carried by most of them,-]{+tie),+} else the working directory's project (R-VAULT-022), and report it in `projectInferred` {+as `{project, source, hint}` +}with[- its-] `source` [-(`links`-]{+`links`+} or [-`cwd`);-]{+`cwd`;+} `--project none` MUST mean no project; a capture made outside any registered project, below the home folder and outside the vault, MUST be tagged with the working folder's slug and record it as `origin`; an id the inventory does not define MUST be named in `projectWarning`.

## Files

```diff
--- a/TC-4.md
+++ b/TC-4.md
@@ -6,4 +6,4 @@
 
-`runtime/tests/test_vault_capture.py` `CaptureTest.test_capture_warns_when_keywords_are_missing`; `runtime/tests/test_vault_scope.py`
-`CaptureRuleTests.test_missing_keywords_warns`; `runtime/tests/test_vault_meta_links.py` `MetaTest.test_capture_warning_names_vg_meta`;
+`runtime/tests/test_vault_capture.py` `CaptureTest.test_capture_without_keywords_is_refused`; `runtime/tests/test_vault_scope.py`
+`CaptureRuleTests.test_missing_keywords_is_refused`; `runtime/tests/test_vault_meta_links.py` `MetaTest.test_capture_without_keywords_is_refused_naming_keywords`;
 `runtime/tests/test_vault_assessment_2026_11_25.py` `ScopeTests.test_capture_derives_keywords_from_vocabulary_tags`.
--- a/TC-7.md
+++ b/TC-7.md
@@ -6,2 +6,5 @@
 
-To be written by #41 in `runtime/tests/`: a capture without keywords and without declared tags exits 2 and writes nothing; `--keywords hackcad` exits 2 naming `--project hackcad`; from a working directory of project A, a capture linking two notes of project B reports `projectInferred: B` with `source: links`.
+`runtime/tests/test_vault_capture_metadata.py` `CaptureMetadataTests.test_capture_without_keywords_is_refused_and_writes_nothing`,
+`test_declared_tags_stand_in_for_keywords`, `test_a_project_id_as_keyword_is_refused_naming_project`,
+`test_project_is_taken_from_the_link_targets`, `test_without_a_majority_the_working_directory_project_stands` and
+`test_explicit_and_none_projects_override_the_links`.
--- a/prose.md
+++ b/prose.md
@@ -8 +8,3 @@
 Captures without keywords, or with the project id given as a keyword, were invisible to scoped queries (VP-40, VP-27), and the working directory's project was given to notes about another subject (VP-32). Capture now refuses the first two and takes the project from the notes it links to first.
+
+As built (#41): the refusal comes before the existence check, so a capture without keywords is refused even when its file already exists. Tags that `KEYWORDS.md` declares still stand in for `--keywords`, so `--tags geometry` alone is enough when `geometry` is declared. The project from links needs a strict majority of the links: one link to a HackCAD note is enough, while two links split between two projects fall back to the working directory.
```
