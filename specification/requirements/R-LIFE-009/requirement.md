---
id: R-LIFE-009
title: Issue context bundle
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-3]
requires: [R-LIFE-008]
reverse_engineered: true
hash: 93e8a3f25a2d
---

C1: `sio context ISSUE` MUST print a first line `# issue <n> · <type> · <labels> · <title>` and then the issue body, cut at 4000 characters.
C2: For each of the issue's spec references, the command MUST print, from the first tier repository that has it, `sio-docs lens <ID>` for a requirement (`R-`) and `sio-docs show <ID>` for any other item, under a heading `# <ID> @ <tier version>`, each item at most once.
C3: The command MUST end with a line `sources: issue#<n> · <tier>@<version> …` naming every tier version and the items printed.
C4: The command MUST print plain text, not JSON.
