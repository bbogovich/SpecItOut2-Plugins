---
id: R-ISSUE-008.CR-1
target: R-ISSUE-008
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: 7ea774c7a3ad
to: 6a9b7936ee74
---

## Clauses

@ meta.source
- [F-ISSUE-3]
+ [F-ISSUE-3, SRC-21]
@ C3 edit
~ The issue client MUST open [-an-]{+every+} issue[- a person files-] at `triage`, [-and one an agent-]{+whoever+} files [-at `under-review`,-]{+it,+} except that in an implementation project[- an agent's `bug` opens at `triage` and-] an agent's issue with an `implemented-by` link opens at `implemented`.
@ C12 insert after C11
+ `issues create --milestone M` MUST set the milestone as `issues edit --milestone` does.

## Files

```diff
--- /dev/null
+++ b/TC-8.md
@@ -0,0 +1,7 @@
+---
+id: TC-8
+title: One starting label; milestone at creation
+verifies: [C3, C12]
+---
+
+An agent's `feature` in an implementation project and its `revision` in a specification project open at `triage`; `--label ready` still opens a complete one at `ready`; an issue already at `under-review` can still be relabelled. `create --milestone "Stage 1"` stores the milestone.
```
