---
id: R-VAULT-016
title: Capture writes and indexes in one operation
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 16
source: [F-VAULT-5]
constrained_by: [A-VAULT-4]
requires: [R-VAULT-005]
reverse_engineered: true
hash: 41bca9faa032
---

C1: `sio-vault capture <title>`, `memory <decision>` and `trouble <symptom>` MUST write a note with the front matter `title`, `type`, `tags`, `keywords`, `projects` (when any), `status`, `confidence`, `source` (when given), `origin` (when set), `created`, `updated`, `session` and `supersedes` (when given) and `links`, followed by `# <title>`, the body and a `## Related` list of its links.
C2: A capture MUST index the note, every note that received a backlink and every note it superseded before returning `{status: "created", path, type, links, backlinked, indexed}`.
C3: A capture MUST be written to `<memoryDir>/<project>/` (a memory or decision note with a project), `<memoryDir>/` (one without), `<dailyDir>/` (a daily note) or `<inboxDir>/` (every other type), named by the slug of `--slug` or of the title (at most 72 characters), unless `--path` names the file.
C4: A capture MUST NOT overwrite an existing note unless `--overwrite` is given; it MUST return `status: "exists"` and leave the file unchanged.
C5: `memory` MUST write a `memory` note of **Decision**, **Why** and **How to apply** (and **Alternatives rejected** and **Evidence** when given), and `trouble` a `troubleshooting` note of **Symptom**, **Root cause**, **Fix** and **Prevention** (and **Tried and rejected** and **Environment** when given); both MUST default to confidence `verified`, to the sources `session decision` and `troubleshooting session`, and to the first 80 characters of the decision or symptom as title.
C6: A capture MUST add its type and its projects to its tags, and `ai-note` for a memory or decision note; an unknown `--type` MUST become `derived`, the confidence MUST default to `derived` and the status to `active`; without `--body`, the type's template body MUST be written.
C7: Capture MUST NOT infer keywords from the text: without `--keywords`, the tags that `KEYWORDS.md` declares MUST stand in and be reported in `keywordsDerived`, and a note left without keywords MUST carry a `warning` that it is invisible to every keyword-scoped query, naming `vg meta <note> --add-keywords`.
C8: Without `--project`, capture MUST take the working directory's project (R-VAULT-022) and report it in `projectInferred`; `--project none` MUST mean no project; a capture made outside any registered project, below the home folder and outside the vault, MUST be tagged with the working folder's slug and record it as `origin`; an id the inventory does not define MUST be named in `projectWarning`.
C9: A created note MUST be recorded in the query log's captures (R-VAULT-023) and logged as a `note_created` event (R-VAULT-024).
C10: `sio-vault log <entry> [--section S] [--date D] [--time HH:MM] [--tags T,…] [--links N,…]` MUST append `- **<time>** <entry> [[links]] #tags` at the end of the `## Work Log` section (or `--section`) of `<dailyDir>/<date>.md`, adding the section when it is missing and creating the daily note with front matter when it does not exist, and MUST index it.
C11: `capture` without a title, `memory` without a decision, `trouble` without a symptom and `log` without an entry MUST be errors.
<!-- file: TC-1.md -->
---
id: TC-1
title: Written, indexed and linked
verifies: [C1, C2]
---

`runtime/tests/test_vault_capture.py` `CaptureTest.test_a_captured_note_is_written_indexed_and_linked`.
<!-- file: TC-2.md -->
---
id: TC-2
title: Routing, overwrite and defaults
verifies: [C3, C4, C6, C11]
---

`sio-vault capture "Some fact" --type toolchain` writes `0-Inbox/some-fact.md` with tags `toolchain`;
`sio-vault memory "Use X" --project p` writes `Memory/p/use-x.md` with tags `ai-note`, `memory` and `p`; a
second identical capture returns `status: exists` and leaves the file's bytes unchanged; `sio-vault log` with
no entry exits 2 with `daily log requires entry text`. No automated test yet.
<!-- file: TC-3.md -->
---
id: TC-3
title: Memory and troubleshooting structure
verifies: [C5]
---

`runtime/tests/test_vault_capture.py` `CaptureTest.test_memory_and_trouble_notes_carry_their_structure`.
<!-- file: TC-4.md -->
---
id: TC-4
title: Keywords
verifies: [C7]
---

`runtime/tests/test_vault_capture.py` `CaptureTest.test_capture_warns_when_keywords_are_missing`; `runtime/tests/test_vault_scope.py`
`CaptureRuleTests.test_missing_keywords_warns`; `runtime/tests/test_vault_meta_links.py` `MetaTest.test_capture_warning_names_vg_meta`;
`runtime/tests/test_vault_assessment_2026_11_25.py` `ScopeTests.test_capture_derives_keywords_from_vocabulary_tags`.
<!-- file: TC-5.md -->
---
id: TC-5
title: Projects and origin
verifies: [C8]
---

`runtime/tests/test_vault_projects.py` `ProjectTests.test_capture_writes_projects_list`,
`test_capture_infers_the_project_from_the_working_directory` and `test_capture_in_an_unlisted_repo_warns`;
`runtime/tests/test_vault_assessment_2026_11_25.py` `OriginTests.test_capture_outside_projects_is_tagged_with_the_folder`.
<!-- file: TC-6.md -->
---
id: TC-6
title: Records of a capture and the daily log
verifies: [C9, C10]
---

`runtime/tests/test_vault_logs.py` `TestWrite.test_capture_appends_note_created`; `runtime/tests/test_vault_assessment_2026_11_25.py`
`FeedbackTests.test_absent_and_capture_after_count_as_correct_absence`. C10: two `sio-vault log` calls on a new
day create `DailyNotes/<date>.md` with one `## Work Log` section holding both entries in order (No automated test yet.).
<!-- file: prose.md -->
Capture writes the full semantic front matter and indexes in the same operation, so the next query already
finds the note. Keywords are never guessed from text: a wrong scope is worse than none, which the warning
makes visible.

Migrated from R-VAULT-015 and R-VAULT-018 of the earlier specification (SRC-17); project inference, the
folder tag and the vocabulary-tag keywords are new.
