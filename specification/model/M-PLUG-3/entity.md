---
id: M-PLUG-3
title: Release folder and marketplace
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: entities
order: 3
reverse_engineered: true
hash: 82d1ba0bc8e5
---

F1: release/<plugin>/<version>/ — one released plugin, without `tests/` or build scripts
F2: release/<plugin>/current — symbolic link to the last built `<version>`
F3: release/.claude-plugin/marketplace.json — `name` `specitout-plugins`, `owner`, `description`, `plugins[]` of `name`, `source` (`./<plugin>/<version>`) and `description`
F4: release/.staging/<plugin>/ — present only during a build or after a failed one
R1: lists: → M-PLUG-1 (3) — one marketplace entry per plugin
I1: A `release/<plugin>/<version>/` folder MUST NOT change after it is first written.
