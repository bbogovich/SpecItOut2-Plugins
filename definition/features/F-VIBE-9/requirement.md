---
id: F-VIBE-9
title: Worktree guard and session context
status: active
version: 0.2.0
rev: 0
page: FEAT.VIBE
slot: features
order: 9
source: [SRC-14, SRC-12]
reverse_engineered: true
hash: d7cb08ac1128
---

G1: Agents working in a prototype must not put documents on main or code in the docs worktree, and every session should start knowing the prototype's state.
C1: Each session starts with one line naming the prototype, its run state (and its freeze tag), its tier versions and its docs worktree.
C2: An edit that would write a documentation tier under main is refused, naming the place in the docs worktree where it belongs.
C3: An edit in the docs worktree outside the documentation folders and their configuration is refused, naming main.
C4: A frozen prototype refuses every edit in either worktree.
C5: The hooks never make a session fail.
AC1: A Write to `design/usecases/UC-GEN-02/usecase.md` under main is denied; the same path in the docs worktree is allowed; `src/app.py` in the docs worktree is denied.
AC2: Outside a prototype the hooks print nothing.
