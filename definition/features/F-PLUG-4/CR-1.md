---
id: F-PLUG-4.CR-1
target: F-PLUG-4
kind: revision
version: 0.4.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: ac47210da7fe
to: ee6a9b6b29c7
---

## Clauses

@ meta.source
- [SRC-12, SRC-15, SRC-18]
+ [SRC-12, SRC-15, SRC-18, SRC-21]
@ C4 edit
~ What a context has loaded is tracked per session and per agent, and forgotten when [-the-]{+that+} [-session-]{+context+} is cleared or [-compacted.-]{+compacted, a subagent's own compaction included.+}
@ C6 edit
~ A build-time audit keeps the registry, the policy files and the skills and agents that request them [-consistent.-]{+consistent, and reports a skill or agent whose instructions use a governed command without loading its policy.+}
@ AC2 edit
~ A repeated `sio-policy need` for topics the context already holds is refused as already [-present.-]{+present, and allowed again after that context was compacted.+}

## Files

(none)
