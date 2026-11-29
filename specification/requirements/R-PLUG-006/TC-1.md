---
id: TC-1
title: Tree comparison
verifies: [C2, C3]
---

`tests/test_build.py`: "same_tree: identical builds match", "same_tree: an exec-bit change differs".
C3's message: change one shipped file without bumping the version and run `./build.sh`: exit 1 with the
message, nothing under `release/` changed. No automated test yet of the message.
