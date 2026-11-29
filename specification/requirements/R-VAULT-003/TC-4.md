---
id: TC-4
title: Launchers through a symbolic link
verifies: [C9]
---

`SpecItOut/tests/test_launchers.py` (section 1) links every executable in `SIO-Vault/bin/` from an unrelated
directory and runs it with `--help`; none reports `_py.sh` or `No such file`.
