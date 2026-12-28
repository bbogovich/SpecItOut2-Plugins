---
id: R-PLUG-024.CR-1
target: R-PLUG-024
kind: correction
version: 0.11.3
date: 2026-12-28
issue: "#45"
summary: "as built (#45): the session's folder is the location OpenCode reports, and a leading ~ is expanded"
from: 69c263f435db
to: bce8e5322209
---

## Clauses

@ C3 replace
- The OpenCode adapter MUST resolve a relative path against the session's working directory before it asks the guard.
+ Before it asks the guard, the OpenCode adapter MUST expand a leading `~` to the home folder and resolve a relative path against the session's working directory, which in OpenCode 2 is the location OpenCode reports to the plugin (`location.directory`), not the folder of the OpenCode process.

## Files

```diff
--- a/TC-1.md
+++ b/TC-1.md
@@ -6,2 +6,2 @@
 
-`SpecItOut/tests/`: the shipped `server.ts`, loaded with a stand-in host in a fixture project. `edit` and `write` of a generated page are refused with `path`, with `filePath` and with a relative path; a `patch` whose second file is a generated page, and one that moves a file onto it, are refused; the same three tools on an ordinary file whose policies are loaded are allowed. The raised message is the guard's reason.
+`SpecItOut/tests/`: the shipped `server.ts`, loaded with a stand-in host in a fixture project. `edit` and `write` of a generated page are refused with `path`, with `filePath` with a relative path and with a path under `~`, while the host process runs in another folder; a `patch` whose second file is a generated page, and one that moves a file onto it, are refused; the same three tools on an ordinary file whose policies are loaded are allowed. The raised message is the guard's reason.
--- a/prose.md
+++ b/prose.md
@@ -5 +5,5 @@
 C4 makes the next renamed argument visible at once instead of silently turning the guard off.
+
+OpenCode 2 runs plugins in a background service whose own folder is not the project's, so the adapter takes the
+session's folder from the plugin context (C3). The same folder is used for shell commands and for recording a
+policy load.
```
