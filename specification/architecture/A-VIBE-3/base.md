---
id: A-VIBE-3
title: VibeItOut hooks
status: active
version: 0.2.0
rev: 0
page: ARCH.VIBE
slot: elements
order: 3
realizes: [F-VIBE-9]
level: module
reverse_engineered: true
hash: 601386a5fe26
---

P1: provides: the SessionStart context line of a prototype
P2: provides: the PreToolUse decision that keeps documents off main, code out of the docs worktree, and a frozen prototype read-only
U1: uses A-VIBE-1 — `scripts/vibe.py hook session-start|pre-tool`
K1: The hooks MUST be declared in `hooks/vibe-hooks.json`, referenced by the `hooks` key of `.claude-plugin/plugin.json`; the shared policy guard's `hooks/hooks.json` runs beside them.
K2: A hook MUST never fail a session: it exits 0 and prints nothing it cannot decide.
<!-- file: prose.md -->
Two small handlers; all of their logic is in `hook()` of `scripts/vibe.py`.
