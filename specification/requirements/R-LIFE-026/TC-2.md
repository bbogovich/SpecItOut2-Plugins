---
id: TC-2
title: Dispatch and missing VibeItOut
verifies: [C4, C6]
---

The dispatch is exercised by every test that runs `bin/sio` (`SpecItOut/tests/test_init_design.py` for `init` and
`handoff`, `SpecItOut/tests/test_proto.py` for `proto`, `SpecItOut/tests/test_stages.py` for the stage steps). The missing-VibeItOut error
has no automated test yet: run `route.sh sio` in a prototype with `SPECITOUT_VIBEITOUT_ROOT` unset and no sibling
plugin; expect exit 2 and the JSON error.
