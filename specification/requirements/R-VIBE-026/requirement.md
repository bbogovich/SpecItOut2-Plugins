---
id: R-VIBE-026
title: "VibeItOut design steps: a mockup per screen"
status: active
version: 0.8.0
rev: 0
page: VIBE.1
slot: reqs
order: 26
hash: 6fbfae741539
source: [F-DOCS-12]
constrained_by: [A-VIBE-4, A-VIBE-5]
requires: [R-VIBE-024, R-DOCS-031, R-ISSUE-032]
---

C1: The `vibe-flow` policy's design step MUST require, for each screen or dialog a prompt adds or changes, a mockup drawn in the tier's pack (policy design-format) or the exemption `mockup: none — <reason>`, in place of "a mockup when one helps".
C2: The `vibe-change` skill's design step MUST say the same and that issues citing a screen with neither are refused at `ready` (R-ISSUE-032); its queue step MUST, on a `mockups_missing` refusal, draw or exempt the named screens and retry, never file the issue at `triage` to get past it.
C3: The `vibe-plan` skill MUST say the same for each stage, and the `prototype-planner` agent MUST list in each stage's issue drafts the screens and dialogs the stage adds, so that their mockups are drawn when the stage is designed.
C4: The `prototype-implementer` agent and the as-built step of `vibe-flow` MUST give a screen the build adds, which the design lacks, a design item with a mockup (a screenshot of the running build, or mockitdown), and MUST NOT remove a mockup without putting one in its place.
C5: The `design-auditor` agent MUST backfill mockups: for each screen with state `missing`, and each exempt screen whose reason says the mockup is to be backfilled, it MUST draw a mockitdown mockup in the tier's pack from the screen's clauses and the app (removing the exemption in the same record), or write an exemption with a reason when no picture can help, and report how many it drew and exempted.
C6: The `vibe-audit` policy's design completeness test MUST name the mockup or exemption per screen, and the `vio-docs mockups` counts.
