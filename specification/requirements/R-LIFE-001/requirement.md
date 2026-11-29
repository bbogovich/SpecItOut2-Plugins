---
id: R-LIFE-001
title: Layouts and tier placement
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-1, SRC-17]
reverse_engineered: true
hash: ec4e1abcb70e
---

C1: `sio init` MUST require `--name`, `--layout` and `--dir`, and `--layout` MUST be one of `federated`, `consolidated`, `standalone` or `custom`.
C2: The layout `federated` MUST place the definition in `<dir>/<name>-Definition`, the design in `<dir>/<name>-Design`, the specification in `<dir>/<name>-Specification` and the implementation in `<dir>/<name>`.
C3: The layout `consolidated` MUST place the definition, the design and the specification in `<dir>/<name>-Specification` and the implementation in `<dir>/<name>`.
C4: The layout `standalone` MUST place every tier in `<dir>/<name>`, and with `--impl <path>` every document tier MUST move to that path with the implementation.
C5: With `--layout custom`, each repeatable `--group` MUST list the tiers one repository holds; a group holding the implementation MUST be the repository `<name>`, and any other group MUST be named `<name>-<Title of its first tier>`.
C6: `sio init` MUST refuse `--group` without `--layout custom`, a custom layout with no group or an unknown tier name, a tier in two groups, and a layout in which no group holds a required tier (`no group holds …`); the design tier is not required when `--design no` or `--design-repo` is given.
C7: `--impl <path>` MUST place the implementation at that path instead of the layout's.
C8: Each repository's manifest MUST give `kind` as the single tier it holds, or as the list of tiers it holds when it holds more than one.
C9: A document tier MUST be written under its source folder — `definition/`, `design/` or `spec/` — with a `VERSION` file in it.
