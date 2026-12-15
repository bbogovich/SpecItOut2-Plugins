---
id: A-ISSUE-7.CR-1
target: A-ISSUE-7
kind: correction
version: 0.5.6
date: 2026-12-14
issue: "#16"
summary: "as built (#16): issue operations split across api.py, issue_write.py, queue_api.py, notes.py and _ctx.py; api re-exports every name"
from: 7a42cf7d96ac
to: e683123fe88d
---

## Clauses

(none)

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -1 +1,2 @@
 Keeps the queue's rules in one module so the CLI, the HTTP API and the app agree.
+The operations that write the queue (`queue_api.py`, part of A-ISSUE-2) apply these rules; this module stays free of I/O.
```
