---
id: F-PLUG-4
title: Policies loaded on demand and enforced by a guard
status: active
version: 0.10.0
rev: 2
page: FEAT.PLUG
slot: features
order: 4
source: [SRC-12, SRC-15, SRC-18, SRC-21, SRC-26]
requires: [F-PLUG-2]
reverse_engineered: true
hash: 2f3168d2d8de
---

G1: An agent's context should carry a policy only when its work needs it, yet a governed command or edit must never run without the policy that governs it.
C1: An agent loads policies by topic with `sio-policy need <topic>…` (`vio-policy` in VibeItOut); agents load their own with `sio-policy show` at start.
C2: A guard, run before every shell command and file edit, refuses a governed command or edit until the context has loaded the governing topics, and names the exact command to run.
C3: The guard refuses edits that must go through a tool: generated site files, the implementation ledger, change history, and released items outside a draft.
C4: What a context has loaded is tracked per session and per agent, and forgotten when that context is cleared or compacted, a subagent's own compaction included.
C5: The same guard serves Claude Code through hooks and other hosts (Qwen Code, OpenCode) through host-neutral commands.
C6: A build-time audit keeps the registry, the policy files and the skills and agents that request them consistent, and reports a skill or agent whose instructions use a governed command without loading its policy.
AC1: In a SpecItOut project, `sio issues comment …` is refused until `sio-policy need issues-client` has run in that context, then allowed.
AC2: A repeated `sio-policy need` for topics the context already holds is refused as already present, and allowed again after that context was compacted.
AC3: A subagent does not inherit its parent's loaded policies.
AC4: Outside any SpecItOut or VibeItOut project the guard allows everything.
AC5: An internal error while deciding whether a policy must be loaded allows the call; an internal error while deciding a refusal of C3 inside a project refuses the call and says that the guard failed.
AC6: In OpenCode 2, an edit, a write and a patch of a generated site file are each refused.
AC7: A shell command that visibly writes to a file C3 protects (a redirection, `tee`, `sed -i`, or a `cp` or `mv` onto it) is refused.
