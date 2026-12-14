---
id: F-PLUG-4
title: Policies loaded on demand and enforced by a guard
status: active
version: 0.2.0
rev: 0
page: FEAT.PLUG
slot: features
order: 4
source: [SRC-12, SRC-15, SRC-18]
requires: [F-PLUG-2]
reverse_engineered: true
hash: ac47210da7fe
---

G1: An agent's context should carry a policy only when its work needs it, yet a governed command or edit must never run without the policy that governs it.
C1: An agent loads policies by topic with `sio-policy need <topic>…` (`vio-policy` in VibeItOut); agents load their own with `sio-policy show` at start.
C2: A guard, run before every shell command and file edit, refuses a governed command or edit until the context has loaded the governing topics, and names the exact command to run.
C3: The guard refuses edits that must go through a tool: generated site files, the implementation ledger, change history, and released items outside a draft.
C4: What a context has loaded is tracked per session and per agent, and forgotten when the session is cleared or compacted.
C5: The same guard serves Claude Code through hooks and other hosts (Qwen Code, OpenCode) through host-neutral commands.
C6: A build-time audit keeps the registry, the policy files and the skills and agents that request them consistent.
AC1: In a SpecItOut project, `sio issues comment …` is refused until `sio-policy need issues-client` has run in that context, then allowed.
AC2: A repeated `sio-policy need` for topics the context already holds is refused as already present.
AC3: A subagent does not inherit its parent's loaded policies.
AC4: Outside any SpecItOut or VibeItOut project the guard allows everything.
AC5: The guard never makes a session fail: an internal error allows the call.
<!-- file: prose.md -->
**Problem.** Loading every policy into every session costs context on work that never needs it; loading none
lets an agent act without the rules.

**Change.** Policies load on demand, once per context, and the guard enforces the cases that need them.

Merged from F-STAF-3 of the earlier definition (SRC-18): its scoped steering (rules that load by path or
command pattern rather than always) is what the registry's `paths` and `bash` patterns do as built.
