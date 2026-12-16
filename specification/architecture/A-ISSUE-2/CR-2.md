---
id: A-ISSUE-2.CR-2
target: A-ISSUE-2
kind: correction
version: 0.7.3
date: 2026-12-16
issue: "#25"
summary: "as built (#25): the facades api.py and query.py re-export public names and the private names callers reach, not every helper"
from: 3db18a1a2be4
to: e83e963ea5a9
---

## Clauses

@ P5 edit
~ provides: `api.py` as the one import point: every [-operation-]{+public+} [-and helper-]{+name+} keeps its name there, re-exported from `issue_write.py`, `queue_api.py`, [-`notes.py`-]{+`notes.py`, `_ctx.py`+} and [-`_ctx.py`-]{+`store.py`; a private helper is re-exported only where a caller or test reaches it through `api` (`_mutate_local`), and the others are imported from their own modules+}

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -5,3 +5,3 @@
 `issue_write.py` (the issue writes), which `queue_api.py` (the work queue) and `notes.py` (page notes) build on,
-and `api.py` imports them all and re-exports every name, so CLI, HTTP server, migration and tests keep calling
-`api.<name>`. No module imports `api`, so there is no import cycle.
+and `api.py` imports them all and re-exports every public name (and the one private name a test reaches), so CLI,
+HTTP server, migration and tests keep calling `api.<name>`; the private helpers the modules share are imported from their own module (#25). No module imports `api`, so there is no import cycle.
```
