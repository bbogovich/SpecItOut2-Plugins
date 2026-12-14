---
id: TC-3
title: Records made inside subagents
verifies: [C5, C6, C10, C11, C12, C13, C14, C15]
---

`SpecItOut/tests/test_cost.py`, with scratch transcripts of a session and two subagents that each mark and record an
issue: each subagent's record holds only its own tokens; a second record in the same subagent holds only what followed the
first; the session's record holds its own tokens and those of a subagent that recorded nothing; the sum of all records
equals the session's total; a failed and a dry-run record move no boundary; `agent` names the agent type, and `report --by
agent` totals it.
