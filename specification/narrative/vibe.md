---
title: "VibeItOut prototyping"
spec_version: 0.1.0
status: draft
updated: 2026-11-29
page_id: VIBE.1
---

# VibeItOut prototyping

The observable behaviour of VibeItOut's own commands, as built in `VibeItOut/scripts/vibe.py`,
`VibeItOut/bin/vio`, the hooks and the skill and agent sources: initialization and adoption
(R-VIBE-001 – R-VIBE-006), run control (R-VIBE-007 – R-VIBE-009), linked commits (R-VIBE-010 – R-VIBE-013),
health (R-VIBE-014 – R-VIBE-016), graduation (R-VIBE-017 – R-VIBE-019), the hooks (R-VIBE-020, R-VIBE-021),
the dispatcher and output conventions (R-VIBE-022, R-VIBE-023), and the skills and agents (R-VIBE-024).
The issue client, `vio-docs` and the build are specified in their own areas.

Every command prints one JSON document and exits 0, 1 (refusal) or 2 (bad usage); these requirements name
the JSON keys and messages the code produces.

<!-- slot: reqs -->

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
