---
id: TC-1
title: Failure inside and outside a project
verifies: [C1, C2, C3, C4]
---

`hook protect` with malformed input exits 2 with the C3 message when run in a project, and 0 without output outside one. With a project whose `.specitout/docs.json` is not valid JSON, an edit exits 2. An edit of a generated page is denied with no policy loaded and creates no mark; an ordinary edit prints nothing. `hooks.json` holds the entry with its matcher, timeout and `onFailure`. The policy hook still exits 0 on malformed input.
