---
id: R-VIBE-024.CR-1
target: R-VIBE-024
kind: revision
version: 0.3.0
date: 2026-12-14
summary: "Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19)"
from: 9889fbebeaa9
to: fbebf9320def
---

## Clauses

@ meta.source
- [F-VIBE-3, F-VIBE-4, F-VIBE-6, F-VIBE-7, F-VIBE-8]
+ [F-VIBE-3, F-VIBE-4, F-VIBE-6, F-VIBE-7, F-VIBE-8, SRC-19]
@ C4 edit
~ The build MUST generate `agents/<name>.md` from `src/agents/registry.json` and `src/agents/bodies/` for `prototype-planner`, `prototype-implementer`, `definition-auditor`, `design-auditor`, `specification-auditor`, `code-auditor` and `site-auditor`, each with its tools, model,{+ effort,+} a first step loading its policies with `vio-policy show`, and its "What you never do" list, and MUST fail on an agent file not in the registry.
@ C5 edit
~ `prototype-planner` and `prototype-implementer` MUST run on the model [-`opus`,-]{+`opus` by default, the planner at effort `high` and the implementer at `medium`,+} and the auditors on [-`sonnet`.-]{+`sonnet` at `medium`.+}
@ C8 insert after C7
+ The vibe-run skill MUST start `prototype-implementer` on `sonnet` for an issue labelled `refactor` when no override is configured, and on `opus` when the issue says it is complex or an earlier attempt failed for a reason other than a question.
@ C9 insert after C8
+ `prototype-implementer` MUST have `autoCompactWindow` 160000.
@ C10 insert after C9
+ The vibe-status skill MUST run forked (`context: fork`) on `haiku` at effort `low`, and no other skill may set a model.

## Files

```diff
--- a/TC-2.md
+++ b/TC-2.md
@@ -3,3 +3,3 @@
 title: Models, tools and the vibe-change contract
-verifies: [C5, C6, C7]
+verifies: [C6, C7]
 ---
--- /dev/null
+++ b/TC-3.md
@@ -0,0 +1,8 @@
+---
+id: TC-3
+title: Models, efforts and forked skills
+verifies: [C5, C8, C9, C10]
+---
+
+`tests/test_build.py` compares `VibeItOut/src/agents/registry.json` with C5 and C9, and the front matter that
+`src/skills.py` generates with C10; it finds the rule of C8 in the vibe-run skill.
```
