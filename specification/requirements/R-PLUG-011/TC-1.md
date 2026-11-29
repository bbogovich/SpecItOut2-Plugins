---
id: TC-1
title: Launchers through a symbolic link
verifies: [C1, C2, C3, C4, C6]
---

`SpecItOut/tests/test_launchers.py`, part 1: every executable in each staged plugin's `bin/` (specitout,
vibeitout, sio-vault), linked from an unrelated directory and run with `--help`, prints no `_py.sh` or "No
such file" error ("<plugin>/bin/<name> runs through a symlink").
