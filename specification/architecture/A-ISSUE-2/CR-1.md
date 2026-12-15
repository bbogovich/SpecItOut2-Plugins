---
id: A-ISSUE-2.CR-1
target: A-ISSUE-2
kind: correction
version: 0.5.6
date: 2026-12-14
issue: "#16"
summary: "as built (#16): issue operations split across api.py, issue_write.py, queue_api.py, notes.py and _ctx.py; api re-exports every name"
from: 0615bb871628
to: 3db18a1a2be4
---

## Clauses

@ P1 edit
~ provides: the issue operations `list_issues`, `show`, `comments`, `labels`, `provision_labels`, `create`, `comment`, `label`, `edit`, `edit_comment`, `close`, [-`reopen`-]{+`reopen`;+} [-(`runtime/specitout/issues/api.py`)-]{+the reads and `provision_labels` are in `runtime/specitout/issues/api.py`, the writes in `issue_write.py`+}
@ P2 edit
~ provides: the queue operations `queue`, `queue_check`, `enqueue`, `dispatch`, `queue_start`, `queue_finish`, `cancel`, `resume`{+ (`runtime/specitout/issues/queue_api.py`)+}
@ P3 edit
~ provides: `sync`, `sync_status`, and the note operations `notes_list`, `notes_add`, `notes_edit`, `notes_promote`{+ (`notes.py`; `sync` and `sync_status` stay in `api.py`)+}
@ P4 edit
~ provides: `Context`, holding the configuration, one index connection and project resolution for one [-invocation-]{+invocation, with the helpers the operation modules share (`_ctx.py`)+}
@ P5 insert after P4
+ provides: `api.py` as the one import point: every operation and helper keeps its name there, re-exported from `issue_write.py`, `queue_api.py`, `notes.py` and `_ctx.py`

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -2 +2,6 @@
 record sync state, commit, reindex the one issue, release, push (forge projects), and report the summary.
+
+The module is split by concern, in one direction only: `_ctx.py` (`Context` and shared helpers) is imported by
+`issue_write.py` (the issue writes), which `queue_api.py` (the work queue) and `notes.py` (page notes) build on,
+and `api.py` imports them all and re-exports every name, so CLI, HTTP server, migration and tests keep calling
+`api.<name>`. No module imports `api`, so there is no import cycle.
```
