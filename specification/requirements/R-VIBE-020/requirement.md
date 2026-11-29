---
id: R-VIBE-020
title: Session-start context line
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 20
source: [F-VIBE-9]
constrained_by: [A-VIBE-3]
reverse_engineered: true
hash: 2542fd1ae5c5
---

C1: The VibeItOut plugin MUST register a SessionStart hook running `scripts/vibe.py hook session-start` with a 10-second timeout.
C2: Inside a prototype, found from the event's `cwd`, the hook MUST print `hookSpecificOutput.additionalContext` reading "VibeItOut prototype <name>: run <state>", then " (frozen <tag>)" when frozen, then ", <tier> <version>" for each item tier, then ", docs worktree <path>. Prompts go through vibe-change; `vio run status` for the queue."
C3: Outside a prototype, or when its input is not JSON, the hook MUST print nothing.
C4: The hook MUST exit 0 in every case, writing any error only to standard error.
