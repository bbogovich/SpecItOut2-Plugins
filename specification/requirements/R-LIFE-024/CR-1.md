---
id: R-LIFE-024.CR-1
target: R-LIFE-024
kind: revision
version: 0.3.0
date: 2026-12-14
summary: "Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19)"
from: 5f61795334af
to: 0df7ec5d93f0
---

## Clauses

@ meta.source
- [F-LIFE-10, SRC-18]
+ [F-LIFE-10, SRC-18, SRC-19]
@ C5 edit
~ Every agent MUST be declared in `SpecItOut/src/agents/registry.json` with `name`, `description`, `stage`, `trigger`, `input`, `model`, {+`effort`, +}`tools`, `policies`, `never` and `shared`, and its own text in `src/agents/bodies/<name>.md`.
@ C6 edit
~ A generated agent MUST carry front matter `name`, `description`, `tools`, [-`model`-]{+`model`, `effort`+} and a `specitout` block (`plugin_version`, `stage`, `trigger`, `input`, `authority`), a generated-file marker, its body, a first step loading its policies (`sio-policy show …`, and `vault-policy …` for `vault-` topics), its `never` list and its shared blocks.
@ C8 insert after C7
+ `definition-author`, `definition-reviewer`, `prototype-analyst`, `ux-designer`, `ux-reviewer`, `verdict-drafter`, `architecture-author`, `architecture-reviewer`, `spec-author`, `spec-reviewer`, `issue-reviewer` and `challenger` MUST run on `opus` at effort `high`.
@ C9 insert after C8
+ `ingest-analyst`, `researcher`, `design-triager`, `queue-analyst`, `implementer`, `tester`, `release-scribe` and `issue-sync-resolver` MUST run on `sonnet` at effort `medium`.
@ C10 insert after C9
+ `spec-reader`, `review-packer`, `test-planner` and `project-initializer` MUST run on `haiku`, `spec-reader` and `review-packer` at effort `low` and the other two at `medium`.
@ C11 insert after C10
+ `implementer` MUST have `autoCompactWindow` 160000.
@ C12 insert after C11
+ The skills `sdd-trace` and `sdd-build` MUST run forked (`context: fork`) on `haiku` at effort `low`, and no other skill may set a model.
@ C13 insert after C12
+ The sdd-review-issues skill MUST start `issue-reviewer` on `sonnet` for an issue that is not a bug when no override is configured.

## Files

```diff
--- /dev/null
+++ b/TC-3.md
@@ -0,0 +1,8 @@
+---
+id: TC-3
+title: Models, efforts and forked skills
+verifies: [C8, C9, C10, C11, C12, C13]
+---
+
+`tests/test_build.py` compares `SpecItOut/src/agents/registry.json` with the table of C8–C11, and the front matter that
+`src/skills.py` generates with C12; it finds the rule of C13 in the sdd-review-issues skill.
```
