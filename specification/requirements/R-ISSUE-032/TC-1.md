---
id: TC-1
title: Refused at ready, through a requirement
verifies: [C1, C2, C3, C4, C5]
---

`runtime/tests/test_issues_design_gate.py`: a prototype fixture whose docs worktree has a design tier naming `swiftui` with `SCR-X-01` (no mockup) and a specification with `R-X-001` (`design: [SCR-X-01.E2]`). `issues create --type feature --spec-ref R-X-001 --label ready` exits 1 with the message of C4 naming `SCR-X-01 (via R-X-001)`, details `mockups_missing` and `pack`, and no issue file is written; `issues create` at `triage` succeeds, and `issues label --set ready` on it is refused with the labels unchanged. A spec-ref `SCR-X-01` directly gives `via` null; `Other:SCR-X-01` is ignored.
