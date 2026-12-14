---
id: R-VIBE-010
title: Commit preconditions and refusals
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 10
source: [F-VIBE-5]
constrained_by: [A-VIBE-1]
reverse_engineered: true
hash: b1496675df19
---

C1: `vio commit` MUST be refused when the prototype is frozen ("the prototype is frozen; nothing more is committed here").
C2: `vio commit` MUST be refused when the docs worktree folder is missing, naming the `git worktree add` command that restores it.
C3: `vio commit` MUST be refused when a selected changed path on main lies under `definition/`, `design/`, `specification/` or `implementation/`, naming the paths and the docs worktree they belong in.
C4: `vio commit` MUST run `vio-docs build` in the docs worktree before selecting document changes, and MUST be refused when the build fails.
C5: `vio commit` MUST be refused when code changed and no document did, unless `--no-doc-change REASON` is given ("code changed but no document did …").
C6: `vio commit` MUST be refused when neither worktree has a selected change ("nothing to commit in either worktree").
C7: `vio commit` MUST be refused, committing nothing, when `vio-docs check` fails in the docs worktree, quoting up to eight FAIL lines.
C8: An absolute `--code` or `--docs` path MUST lie inside its worktree, or `vio commit` MUST be refused ("<path> is not inside <worktree>").
<!-- file: TC-1.md -->
---
id: TC-1
title: Code without documents
verifies: [C5]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_04_commit_refuses_code_without_documents` — exit 1, error contains "no document".
<!-- file: TC-2.md -->
---
id: TC-2
title: Failing check
verifies: [C7]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_07_commit_refuses_failing_check` — a feature folder `F-1` holding `id: F-9` makes `vio commit` exit 1 with "check fails", and the docs worktree's HEAD is unchanged.
<!-- file: TC-3.md -->
---
id: TC-3
title: Documents on main
verifies: [C3]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_08_commit_refuses_documents_on_main` — `definition/x.md` on main gives exit 1 and "belong in".
<!-- file: TC-4.md -->
---
id: TC-4
title: Other refusals
verifies: [C1, C2, C4, C6, C8]
---

A frozen prototype, a removed docs worktree, a broken `site.yml`, clean worktrees and `--code /elsewhere/x` each make `vio commit` exit 1 with the message of C1, C2, C4, C6 and C8. No automated test yet.
<!-- file: prose.md -->
Every refusal happens before the first commit, so a refused `vio commit` leaves both branches as they
were. The build runs first so the compiled site is part of the document changes.
