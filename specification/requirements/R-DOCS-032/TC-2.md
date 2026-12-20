---
id: TC-2
title: requirements.txt and machine paths
verifies: [C3, C4, C5]
---

`SpecItOut/tests/test_design_tier.py`: the first `requirements.txt` of a design-tier site contains the line `mockitdown[markdown]>=0.5,<0.6`; with `HOME` set in the environment of `build`, neither it nor the project's absolute path appears in `mkdocs.yml`, `requirements.txt` or any other generated file; an existing `requirements.txt` without mockitdown is left byte-for-byte unchanged and `coverage` prints the warning of C4.
