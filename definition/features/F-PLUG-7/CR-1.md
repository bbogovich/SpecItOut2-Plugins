---
id: F-PLUG-7.CR-1
target: F-PLUG-7
kind: revision
version: 0.10.0
date: 2026-12-28
issue: "#45"
summary: "guard failures: protected files stay protected; VibeItOut in OpenCode (#45, #46, #47)"
from: 8c71e7d73d63
to: 26fd2a24f27f
---

## Clauses

@ meta.source
- [SRC-9, SRC-12]
+ [SRC-9, SRC-12, SRC-26]
@ C1 edit
~ `sio-opencode` [-(SpecItOut)-]{+(SpecItOut), `vio-opencode` (VibeItOut)+} and `sio-vault-opencode` (SIO-Vault) install a plugin into OpenCode 2.x: the hooks adapter, the skills, the agents and, for SIO-Vault, the vault policies.
@ AC2 edit
~ Installing SpecItOut{+ or VibeItOut+} without `--project` is refused.
@ AC3 insert after AC2
+ In a prototype opened in OpenCode 2, editing a document path under main and editing source code in the docs worktree are refused, as in Claude Code.

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -3,2 +3,2 @@
 **Change.** One installer, shared by the plugins, writes each part where OpenCode looks for it, and converts
-Claude Code agent definitions to OpenCode's format. VibeItOut has no launcher for it yet.
+Claude Code agent definitions to OpenCode's format.
```
