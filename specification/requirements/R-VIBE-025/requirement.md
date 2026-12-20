---
id: R-VIBE-025
title: "Health: screens without a mockup"
status: active
version: 0.10.3
rev: 1
page: VIBE.1
slot: reqs
order: 25
hash: f399651fda2d
source: [F-DOCS-12]
constrained_by: [A-VIBE-1]
requires: [R-VIBE-014, R-DOCS-031]
refs: [ADR-VIBE-3, R-DOCS-031, R-ISSUE-032]
---

C1: When the docs worktree has a design tier, `vio health` MUST report `mockups` with the counts of R-DOCS-031.C1 (`drawn`, `exempt`, `missing`), the tier's `pack` (null when none is named) and `screens_without_mockup`, the sorted IDs of the screens whose state is `missing`.
C2: When `missing` is at least 1, `vio health` MUST add the document signal `<n> screen(s) without a mockup or exemption: draw them or run vio-docs mockups exempt` to `advice`, and `design tier names no mockup pack: vio-docs mockups pack <id>` when none is named.
C3: These signals MUST be amber at most and MUST NOT hold the queue (ADR-VIBE-3); the refusal of ready and enqueue is the issue client's (R-ISSUE-032).
C4: Without a design tier, `vio health` MUST omit `mockups` and `screens_without_mockup`.
C5: When the design tier cannot be read (the documents library fails or prints something unreadable, or the tier does not load), `vio health` MUST still print its JSON with every other key, omit `mockups` and `screens_without_mockup`, add `mockups_unavailable` with the reason and no signal, and MUST NOT turn red for it.
