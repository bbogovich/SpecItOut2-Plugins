---
id: TC-2
title: What counts as a mockup, and the exemption
verifies: [C2, C3, C6]
---

`SpecItOut/tests/test_design_tier.py`, pack named: each of `screen.mockitdown`, `mockup.html` and a top-level `mockup.png` makes the screen pass; a `mockitdown` fence in `prose.md` alone does not; `mockup: none — a system dialog` passes, as does `mockup: none - a system dialog`; `mockup: none`, `mockup: todo` and `mockup: none — …` on a use case are check errors; a screen with both a `.mockitdown` file and an exemption passes with the stale-exemption warning in `coverage`.
