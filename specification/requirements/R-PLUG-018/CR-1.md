---
id: R-PLUG-018.CR-1
target: R-PLUG-018
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: 9bb3f1efb9a7
to: c8a72c1a9bd9
---

## Clauses

@ meta.source
- [F-PLUG-4]
+ [F-PLUG-4, SRC-21]
@ C2 replace
- The post-tool hook, and `sio-policy record --bash CMD --session S [--agent A]`, MUST mark the registered topics of a completed `policy need|show` command, unless the tool response is `interrupted` or `is_error`.
+ The post-tool hook, and `sio-policy record --bash CMD --session S [--agent A]`, MUST mark the registered topics of each simple command of a completed command line that is itself `policy need|show`, unless the tool response is `interrupted` or `is_error`.
@ C3 edit
~ A session start whose source is `clear` [-or-]{+MUST+} [-`compact`,-]{+delete that session's marks, and one whose source is `compact` the marks of its main context only,+} by the hook or by `sio-policy start [---source`, MUST delete that session's marks.-]{+--source`.+}
@ C6 edit
~ In a project, the session start MUST give context [-ending in-]{+holding+} `Topics: <registered topics, [-sorted>.`;-]{+sorted>.` and the model rule: the configured `models` overrides by agent, or that there are none, and that an agent without an override starts on its own default;+} outside one it MUST give none.
@ C9 insert after C8
+ The policy guard MUST ignore a subagent's mark older than the newest `compact_boundary` record in that subagent's transcript, `<transcript_path without .jsonl>/subagents/agent-<agent_id>.jsonl` (or `transcript_path` itself when it is that file); a missing or unreadable transcript MUST leave the marks valid.
@ C10 insert after C9
+ VibeItOut's own session-start line MUST NOT repeat the model rule.

## Files

```diff
--- /dev/null
+++ b/TC-3.md
@@ -0,0 +1,7 @@
+---
+id: TC-3
+title: Compaction inside a subagent
+verifies: [C3, C6, C9, C10]
+---
+
+Replay the hook events of agent `a1` with a transcript: after `show vibe-flow`, `vio commit` is allowed; append a `compact_boundary` record with a later timestamp: `vio commit` is denied, `need vibe-flow` is allowed, and after it `vio commit` is allowed. A transcript without a boundary, or none at all, changes nothing. A session start with source `compact` keeps `a1`'s marks and drops `main`'s. With `models.implementer` set, the start text names it; with none it says so. Both hooks together give the model rule once. One guard call on a 100 MB transcript stays under one second.
--- a/prose.md
+++ b/prose.md
@@ -2 +2,3 @@
 `shared/hooks/hooks.json`, shipped by SpecItOut and VibeItOut.
+Claude Code documents no hook for a subagent's own compaction, but it logs each one in the subagent's
+transcript; comparing times is enough. A policy loaded just before a compaction may be loaded twice.
```
