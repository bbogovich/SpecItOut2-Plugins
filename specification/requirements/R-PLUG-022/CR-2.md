---
id: R-PLUG-022.CR-2
target: R-PLUG-022
kind: correction
version: 0.3.1
date: 2026-12-14
issue: 2
summary: "as built (#2): the session named by CLAUDE_CODE_SESSION_ID is preferred to the newest file (C2); TC-2 automated"
from: c112631849da
to: 8985d9707e19
---

## Clauses

@ C2 edit
~ `sio-cost record` MUST read the transcript named by `--transcript`,{+ else the file of the session named by `CLAUDE_CODE_SESSION_ID` when it exists,+} else the newest `~/.claude/projects/<folder>/*.jsonl` for the working directory or the nearest parent that has one (the folder name being the path with every non-alphanumeric character as `-`), together with its `<session>/subagents/agent-*.jsonl`.

## Files

```diff
--- a/TC-2.md
+++ b/TC-2.md
@@ -10,2 +10,3 @@
 output 9; with `pricing` `{"claude-*": {"input": 3}}` each row has `usd`; `sio-cost report --by model` sorts
-largest first; `--page` writes `index.md`. Without a transcript, `record` exits 1. No automated test yet.
+largest first; `--page` writes `index.md`. Without a transcript, `record` exits 1; with `CLAUDE_CODE_SESSION_ID` set to the older of two session files in the project's
+folder, the session is that one, and without it the newest. Automated in `SpecItOut/tests/test_cost.py`.
--- a/prose.md
+++ b/prose.md
@@ -5 +5,8 @@
 were ignored, so each subagent's record counted the whole session since its last record again.
+
+A shell of Claude Code, a subagent's included, has `CLAUDE_CODE_SESSION_ID`; the recorder prefers that session's file to the newest
+file of the folder, which another session running in the same project may have written to since.
+
+The record command a call was made from is found in the transcripts: the one with no result yet. With several subagents
+recording in parallel, the call's `--issue` narrows them; a forked subagent's transcript replays its parent's messages with
+their request IDs, so a request found in the session's own file is counted once, for the session.
```
