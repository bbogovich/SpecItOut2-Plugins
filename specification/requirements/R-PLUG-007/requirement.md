---
id: R-PLUG-007
title: The generated marketplace
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 7
source: [F-PLUG-1]
constrained_by: [A-PLUG-1, M-PLUG-3]
requires: [R-PLUG-006]
reverse_engineered: true
hash: 45f6fdb780a3
pins: [specification@0.7.1]
---

C1: After releasing, the release builder MUST write `release/.claude-plugin/marketplace.json` from the repository's `marketplace.json`, with each plugin entry's `source` set to `./<plugin>/<version>`.
C2: The written marketplace MUST list exactly the built plugins, in the order `sio-vault`, `specitout`, `vibeitout`, keeping every other key of the marketplace and of each entry.
C3: When `marketplace.json` has no entry for a built plugin, the release builder MUST print `FAIL marketplace.json has no entry for <names>` and exit 1.
C4: When `claude` is on the PATH, the release builder MUST run `claude plugin validate .` in `release/` and exit 1 when it fails, printing `VALID marketplace` when it passes.
