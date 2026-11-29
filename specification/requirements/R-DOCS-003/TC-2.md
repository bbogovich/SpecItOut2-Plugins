---
id: TC-2
title: Tracked set and hash
verifies: [C1, C3]
---

`SpecItOut/tests/test_first_release.py`: "check passes after the first release" and "check passes after the second release" (the hash recomputed from the files matches the stored one). Not yet automated: a `notes.txt` in an item folder of a tier tracking only `.md` changes no hash; a scoped item's files are not part of its parent's state. No automated test yet.
