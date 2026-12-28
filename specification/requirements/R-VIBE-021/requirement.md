---
id: R-VIBE-021
title: Worktree guard
status: active
version: 0.11.0
rev: 1
page: VIBE.1
slot: reqs
order: 21
source: [F-VIBE-9, SRC-26]
constrained_by: [A-VIBE-3, ADR-VIBE-1]
reverse_engineered: true
hash: 2660f4b9e8ef
---

C1: The VibeItOut plugin MUST register a PreToolUse hook for `Edit`, `Write`, `MultiEdit` and `NotebookEdit` running `scripts/vibe.py hook pre-tool` with a 10-second timeout, which reads the target from `file_path`, `notebook_path` or `path`.
C2: When the prototype is frozen, the guard MUST deny an edit to any path under main or the docs worktree ("the prototype is frozen (graduation); it is read-only now").
C3: The guard MUST deny an edit under main whose path relative to main begins with `definition/`, `design/`, `specification/` or `implementation/`, naming the same path in the docs worktree.
C4: The guard MUST deny an edit under the docs worktree outside `definition/`, `design/`, `specification/`, `implementation/`, `site.yml`, `.specitout/` and `.gitignore`, naming the same path on main.
C5: A denial MUST be printed as `hookSpecificOutput` with `hookEventName: "PreToolUse"`, `permissionDecision: "deny"` and a `permissionDecisionReason` starting "VibeItOut: "; an allowed edit MUST print nothing.
C6: Outside a prototype the guard MUST exit 0 and print nothing; inside one, an internal error or an unreadable event while deciding C2 to C4 MUST exit 2 with `VibeItOut: the worktree guard failed (<error>); the edit was refused` on standard error, and the hook MUST be registered with `onFailure: "block"`.
