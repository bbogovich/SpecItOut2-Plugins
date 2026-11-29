---
id: TC-1
title: Marketplace written
verifies: [C1, C2, C3, C4]
---

Check after `./build.sh`: `release/.claude-plugin/marketplace.json` has `name` `specitout-plugins`, the owner
and description of `marketplace.json`, and three entries whose `source` values are `./sio-vault/<v>`,
`./specitout/<v>`, `./vibeitout/<v>` matching each `plugin.json`; the build printed `VALID marketplace`.
Removing an entry from `marketplace.json` makes the build exit 1 with the FAIL line. No automated test yet.
