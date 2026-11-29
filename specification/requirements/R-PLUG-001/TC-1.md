---
id: TC-1
title: The build's own tests gate staging
verifies: [C1]
---

`tests/test_build.py` is the build's own test; it is run by `build.py` before anything is staged. Check: make
it fail (for example an `expect(…, False)`), run `./build.sh`: exit 1, `FAIL tests/test_build.py`, no
`release/.staging`. No automated test yet of the gate itself.
