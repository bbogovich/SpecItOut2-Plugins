---
id: TC-2
title: Release layout
verifies: [C1, C4, C5, C6, C7]
---

Check after `./build.sh`: `readlink release/<plugin>/current` prints the version in the plugin's
`plugin.json`; `release/<plugin>/<version>/` has no `tests/`; `release/.staging` is absent; a second run
prints `release: <plugin> <version> (unchanged)` for all three. No automated test yet.
