---
id: TC-2
title: Skills and agents say it
verifies: [C4, C5, C6, C7]
---

`./build.sh` (`SpecItOut/scripts/build_plugin.py`): the generated `sdd-design` skill and the `ux-designer`, `ux-reviewer` and `design-triager` agents contain the obligations of C4–C7 (a test asserts `mockup: none` in each of the first three and `mockitdown` in the fourth), no longer say "a mockup when one helps", and stay within their word budgets.
