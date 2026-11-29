---
id: TC-1
title: VibeItOut build step in a full build
verifies: [C1, C2, C3, C4, C5, C6, C7]
---

Run by `build.py` on every build; its summary line is printed. Check: `grep -r 'prog="vio"'
release/vibeitout/current/lib/specitout/sio.py` matches; no `mcp` path exists under
`release/vibeitout/current/lib/`; a released agent carries `vibeitout:` and `vio-policy show`. A skill
description over 40 words fails the step. `VibeItOut/tests/test_vibe.py` then runs against the stage.
