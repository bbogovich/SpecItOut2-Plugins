---
id: TC-2
title: A full build
verifies: [C2, C3, C4, C5, C6, C7, C8]
---

Run `./build.sh` on a clean checkout: each plugin's build-step summary line is printed, then `PASS
<plugin>/tests/<name>` for every staged test, and the last line is `build: OK — sio-vault <v>, specitout <v>,
vibeitout <v> in release/`. Then break one staged test (for example add a failing assertion to
`SpecItOut/tests/test_delegate.py`): the build prints `FAIL specitout: tests/test_delegate.py`, exits 1,
leaves `release/.staging/` and adds no version folder. No automated test yet.
