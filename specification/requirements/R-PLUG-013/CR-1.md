---
id: R-PLUG-013.CR-1
target: R-PLUG-013
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: fdbddacca6cc
to: b9e3eb49a7f8
---

## Clauses

@ meta.source
- [F-PLUG-3]
+ [F-PLUG-3, SRC-21]
@ C6 edit
~ [-The-]{+For hosts other than `claude`, whose vault rules SIO-Vault's session start gives, the+} block between `<!-- specitout:vault-policy:begin -->` and `<!-- specitout:vault-policy:end -->` in the host's global file [-(`~/.claude/CLAUDE.md`, `~/.qwen/QWEN.md`-]{+(`~/.qwen/QWEN.md`+} or `~/.config/opencode/AGENTS.md`) MUST equal `templates/global-claude-md.md`: a missing block MUST be reported, and appended only with `--repair`; a differing block MUST be reported and never rewritten.

## Files

```diff
--- /dev/null
+++ b/TC-3.md
@@ -0,0 +1,7 @@
+---
+id: TC-3
+title: No context block for Claude Code
+verifies: [C6]
+---
+
+With host `claude` and a `CLAUDE.md` without the block, or with another text, the check reports nothing about it and `--repair` leaves the file alone; with host `qwen` a missing block is reported. The template names no personal vault path.
```
