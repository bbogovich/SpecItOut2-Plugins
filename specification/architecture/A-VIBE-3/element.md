---
id: A-VIBE-3
title: VibeItOut hooks
status: active
version: 0.11.0
rev: 1
page: ARCH.VIBE
slot: elements
order: 3
realizes: [F-VIBE-9]
level: module
reverse_engineered: true
hash: c984b3e0625f
refs: [A-VIBE-1, R-VIBE-021]
---

P1: provides: the SessionStart context line of a prototype
P2: provides: the PreToolUse decision that keeps documents off main, code out of the docs worktree, and a frozen prototype read-only
U1: uses A-VIBE-1 — `scripts/vibe.py hook session-start|pre-tool`
K1: The hooks MUST be declared in `hooks/vibe-hooks.json`, referenced by the `hooks` key of `.claude-plugin/plugin.json`; the shared policy guard's `hooks/hooks.json` runs beside them.
K2: The session-start hook MUST never fail a session: it exits 0 and prints nothing it cannot decide. The pre-tool hook refuses the edit when it fails inside a prototype (R-VIBE-021.C6).
