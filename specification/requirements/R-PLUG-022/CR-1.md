---
id: R-PLUG-022.CR-1
target: R-PLUG-022
kind: revision
version: 0.3.0
date: 2026-12-14
summary: "Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19)"
from: caf5bb0b2558
to: c112631849da
---

## Clauses

@ meta.source
- [F-PLUG-6]
+ [F-PLUG-6, SRC-19]
@ C5 replace
- `sio-cost record` MUST cover the events since the previous `sio-cost record` command of the main transcript, split at each `sio-cost mark <task>` into tasks, the part before the first mark being `unmarked`.
+ `sio-cost record` MUST find the transcript it was called from, the session's or a subagent's, as the one whose `record` command has no result yet (the newest such command), and the session's transcript when there is none.
@ C6 edit
~ `sio-cost record` MUST append one record per{+ agent,+} task and model to `ledger.costs` of `.specitout/docs.json` (relative to the project root), else `.specitout/costs.jsonl`, unless `--dry-run` is given.
@ C10 replace
- `sio-cost report [--by requirement|issue|task|model]` (default `requirement`) MUST total tokens and `usd` per key, divide a record shared by several requirements equally among them, and sort by total tokens, largest first; `--page` MUST write `index.md` beside the costs file, marked as generated.
+ `sio-cost report [--by requirement|issue|task|model|agent]` (default `requirement`) MUST total tokens and `usd` per key, divide a record shared by several requirements equally among them, and sort by total tokens, largest first; `--page` MUST write `index.md` beside the costs file, marked as generated.
@ C11 insert after C10
+ A record called from a subagent MUST cover that subagent's own events since the later of its previous successful record and the session's previous successful record, split at the marks in its own transcript.
@ C12 insert after C11
+ A record called from the session MUST cover, since the session's previous successful record, the session's own events, split at its marks, and each subagent's events that no successful record of that subagent covers, under the session's task at their time.
@ C13 insert after C12
+ A `record` command whose result is an error, or that has `--dry-run` or `--help`, MUST NOT count as a previous record.
@ C14 insert after C13
+ Each record MUST carry `agent`: `main`, or the `agentType` of the subagent's `agent-<id>.meta.json` (`unknown` without one).
@ C15 insert after C14
+ `sio-cost report --by agent` MUST total a record without `agent` under `(none)`.

## Files

```diff
--- /dev/null
+++ b/TC-3.md
@@ -0,0 +1,11 @@
+---
+id: TC-3
+title: Records made inside subagents
+verifies: [C5, C6, C10, C11, C12, C13, C14, C15]
+---
+
+`SpecItOut/tests/test_cost.py`, with scratch transcripts of a session and two subagents that each mark and record an
+issue: each subagent's record holds only its own tokens; a second record in the same subagent holds only what followed the
+first; the session's record holds its own tokens and those of a subagent that recorded nothing; the sum of all records
+equals the session's total; a failed and a dry-run record move no boundary; `agent` names the agent type, and `report --by
+agent` totals it.
--- a/prose.md
+++ b/prose.md
@@ -2 +2,4 @@
 stored between calls.
+
+A subagent has its own transcript file beside the session's, with its own marks and records; before 0.3.0 those
+were ignored, so each subagent's record counted the whole session since its last record again.
```
