---
id: R-VIBE-021
title: Worktree guard
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 21
source: [F-VIBE-9]
constrained_by: [A-VIBE-3, ADR-VIBE-1]
reverse_engineered: true
hash: ab8704c94e44
---

C1: The VibeItOut plugin MUST register a PreToolUse hook for `Edit`, `Write`, `MultiEdit` and `NotebookEdit` running `scripts/vibe.py hook pre-tool` with a 10-second timeout, which reads the target from `file_path`, `notebook_path` or `path`.
C2: When the prototype is frozen, the guard MUST deny an edit to any path under main or the docs worktree ("the prototype is frozen (graduation); it is read-only now").
C3: The guard MUST deny an edit under main whose path relative to main begins with `definition/`, `design/`, `specification/` or `implementation/`, naming the same path in the docs worktree.
C4: The guard MUST deny an edit under the docs worktree outside `definition/`, `design/`, `specification/`, `implementation/`, `site.yml`, `.specitout/` and `.gitignore`, naming the same path on main.
C5: A denial MUST be printed as `hookSpecificOutput` with `hookEventName: "PreToolUse"`, `permissionDecision: "deny"` and a `permissionDecisionReason` starting "VibeItOut: "; an allowed edit MUST print nothing.
C6: The guard MUST exit 0 in every case and never fail the session.
<!-- file: TC-1.md -->
---
id: TC-1
title: Wrong worktree
verifies: [C3, C4, C5]
---

`VibeItOut/tests/test_vibe.py`: `DesignTier.test_03_hook_guards_design` — a Write to `<main>/design/usecases/UC-GEN-02/usecase.md` is denied, the same path in the docs worktree is not, and `<docs>/src/app.py` is denied.
<!-- file: TC-2.md -->
---
id: TC-2
title: Registration, frozen prototype, robustness
verifies: [C1, C2, C6]
---

`VibeItOut/hooks/vibe-hooks.json` has the matcher `Edit|Write|MultiEdit|NotebookEdit` and `timeout: 10`; after a freeze a Write to `<docs>/definition/x.md` is denied with the C2 reason; malformed input exits 0 with no output. No automated test yet.
<!-- file: prose.md -->
Bash commands are not guarded here; the shared policy guard (`hooks/hooks.json`) runs beside this one.
