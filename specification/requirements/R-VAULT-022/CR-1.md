---
id: R-VAULT-022.CR-1
target: R-VAULT-022
kind: revision
version: 0.10.0
date: 2026-12-20
issue: "#34"
summary: "#34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42)"
from: 1717f2fa2922
to: b6a38e1032bd
---

## Clauses

@ C9 insert after C8
+ The inventory MAY name, for a project, `predecessor` and `related` project ids (columns of its table); `--project <id>` MUST then also keep seeds from those projects, list them in `scope.projects_followed`, and `--project-strict` MUST scope to the named projects alone.
@ C10 insert after C9
+ `sio-vault doctor` MUST report each project id that notes carry and the inventory does not define (`unregistered_projects`), with its note count and up to three sample paths.
@ C11 insert after C10
+ Without a `projects:` or legacy `project:` value, the indexer MUST take as projects the note's tags that are inventory ids, before the folder.
@ C12 insert after C11
+ `sio-vault keywords backfill [--out FILE]` MUST write no note and return, for every note under the inbox without keywords or without projects, the proposed keywords (from its projects' most used keywords and its link targets' keywords) and projects (from its link targets), with the reasons.
@ C13 insert after C12
+ `sio-vault keywords backfill --apply FILE` MUST write only the reviewed plan's entries, skip missing, read-only and changed notes with a reason each, and re-index the notes it wrote.

## Files

```diff
--- /dev/null
+++ b/TC-4.md
@@ -0,0 +1,7 @@
+---
+id: TC-4
+title: Followed projects, unregistered ids, tags and backfill
+verifies: [C9, C10, C11, C12, C13]
+---
+
+To be written by #40, #41 and #42 in `runtime/tests/`: with `vibeitout` related to `specitout`, `--project specitout` returns a vibeitout note and `--project-strict` does not; `doctor` lists an id only notes carry; a note tagged `mockitdown` without `projects:` is in `--project mockitdown`; `keywords backfill` on a fixture inbox proposes keywords and writes nothing, and `--apply` writes exactly the plan and skips a note changed since.
--- a/prose.md
+++ b/prose.md
@@ -4 +4,3 @@
 New in this specification.
+
+Project scope missed a subject's core notes filed under a predecessor or related project (VP-37) or under an id the inventory does not register (VP-41); notes tagged with a project id were invisible to `--project` (VP-33). Inbox notes without keywords or projects drop out of every scoped query (VP-7, VP-40: a keyword-less QuickXplain note missed by `--keyword cad`); the backfill proposes, the developer reviews the plan, and only then is it applied.
```
