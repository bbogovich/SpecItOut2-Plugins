---
id: R-PLUG-006
title: Release folders, immutable versions and current links
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 6
source: [F-PLUG-1]
constrained_by: [A-PLUG-1, M-PLUG-3]
decisions: [ADR-PLUG-5]
requires: [R-PLUG-005]
reverse_engineered: true
hash: 44c9c6e9be97
pins: [specification@0.7.1]
---

C1: The release builder MUST release each plugin into `release/<plugin>/<version>/`.
C2: When that folder already exists with the same file paths, the same bytes and the same executable bits as the stage, the release builder MUST keep it and report the plugin `unchanged`.
C3: When that folder exists with different contents, the build MUST fail with `<plugin> <version> is already released with different contents — bump the version in <Folder>/.claude-plugin/plugin.json (and its CHANGELOG)`.
C4: The release builder MUST NOT move anything into `release/` unless every plugin staged, built, passed its tests, validated and passed C3.
C5: The release builder MUST move a new version's stage to its folder and print `release: <plugin> <version> (new|unchanged)`.
C6: After each release, `release/<plugin>/current` MUST be a symbolic link with the relative target `<version>`, replacing any earlier link, for an unchanged version too.
C7: The release builder MUST remove `release/.staging` after releasing.
