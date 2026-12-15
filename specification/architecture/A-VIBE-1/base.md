---
id: A-VIBE-1
title: Prototype command module (scripts/vibe.py)
status: active
version: 0.2.0
rev: 0
page: ARCH.VIBE
slot: elements
order: 1
realizes: [F-VIBE-1, F-VIBE-2, F-VIBE-4, F-VIBE-5, F-VIBE-6, F-VIBE-7, F-VIBE-8, F-VIBE-10]
level: module
reverse_engineered: true
hash: 2af8296a367d
---

P1: provides: `vio init --layout prototype`, `vio run play|pause|stop|status|next`, `vio commit`, `vio health` and `vio graduate --check|--freeze|--to`, each printing one JSON document
P2: provides: the hook handlers `hook session-start` and `hook pre-tool` (A-VIBE-3)
U1: uses the issue client, through A-VIBE-2 (`vio issues show|queue|list|dispatch`) — queue entries, dependencies, spec refs, labels
U2: uses the documents tool (`lib/sio_docs.py`: `build`, `check`, `suspects`, `coverage`, `ledger status`) — the docs worktree
U3: uses the shared lifecycle (`scripts/lifecycle.py`: `impl_plan`, `LAYOUTS`, `init`) — implementation templates and the SpecItOut repositories at graduation
U4: uses git — branches, worktrees, commits, tags and the commit lock
K1: The module MUST use the Python standard library only.
K2: The module MUST NOT discard work: no `git reset`, no checkout or deletion of a worktree's changed files.
D1: owns M-VIBE-1 (the run state) and writes M-VIBE-2 (the prototype manifest) and M-VIBE-3 (the commit trailers)
<!-- file: prose.md -->
`VibeItOut/scripts/vibe.py` is the only VibeItOut-specific program; everything else it calls is shared
with SpecItOut. It holds no long-lived state of its own beyond the run state file.
