---
id: TC-2
title: Refused clashes
verifies: [C3, C5]
---

`tests/test_build.py`: "an own topic named like a shared one is refused". C5: no automated test yet; check by
adding `"extend": {"nope": {"paths": ["x/"]}}` to a plugin registry: staging fails with the message.
