---
id: R-VIBE-025
title: "Health: screens without a mockup"
status: active
version: 0.8.0
rev: 0
page: VIBE.1
slot: reqs
order: 25
hash: 5dae6551e78e
source: [F-DOCS-12]
constrained_by: [A-VIBE-1]
requires: [R-VIBE-014, R-DOCS-031]
---

C1: When the docs worktree has a design tier, `vio health` MUST report `mockups` with the counts of R-DOCS-031.C1 (`drawn`, `exempt`, `missing`), the tier's `pack` (null when none is named) and `screens_without_mockup`, the sorted IDs of the screens whose state is `missing`.
C2: When `missing` is at least 1, `vio health` MUST add the document signal `<n> screen(s) without a mockup or exemption: draw them or run vio-docs mockups exempt` to `advice`, and `design tier names no mockup pack: vio-docs mockups pack <id>` when none is named.
C3: These signals MUST be amber at most and MUST NOT hold the queue (ADR-VIBE-3); the refusal of ready and enqueue is the issue client's (R-ISSUE-032).
C4: Without a design tier, `vio health` MUST omit `mockups` and `screens_without_mockup`.
<!-- file: TC-1.md -->
---
id: TC-1
title: Health counts the screens
verifies: [C1, C2, C3, C4]
---

`VibeItOut/tests/test_vibe.py`: a prototype whose design tier has one drawn and two missing screens and no pack gives `mockups` `{drawn: 1, exempt: 0, missing: 2}`, `pack` null, `screens_without_mockup` with both IDs, the two advice lines and a status no worse than amber from them; after `mockups exempt --missing`, the advice is gone; a prototype without a design tier has neither key.
<!-- file: prose.md -->
Decision 1 on issue #6 counts screens without a mockup in health as well as in coverage. Health reads the same
JSON as `vio-docs mockups`, so the two never disagree. Like the other document signals it is information
that brings the audit forward; the hard stop is the check error and the issue client's refusal.
