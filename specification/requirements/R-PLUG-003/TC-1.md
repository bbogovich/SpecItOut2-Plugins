---
id: TC-1
title: VibeItOut's renamed launchers run
verifies: [C1, C2]
---

VibeItOut's build step smoke-tests `bin/vio-docs --help`, `bin/vio-policy list`, `bin/vio-cost --help` and
`bin/vio-delegate --help` (`VibeItOut/scripts/build_vibeitout.py`, `smoke`); `VibeItOut/tests/test_vibe.py`
runs the staged `bin/vio-docs`. These pass only when the renamed launchers exist and call renamed commands.
