---
id: R-LIFE-013
title: Handoff and reconcile
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-5, SRC-18]
reverse_engineered: true
hash: 121f6fb6fa9e
---

C1: `sio handoff --to PATH` MUST hand off the `--tier` named, defaulting to the first document tier the project holds with a version, and MUST refuse a project without one (`this project has no tier with a VERSION to hand off`) or a tier it does not hold.
C2: Handoff MUST read the changed items with `sio-docs changes <from> <to>`, `--from` defaulting to `0.0.0` and `<to>` being the tier's current version.
C3: Handing off the definition into a project with a design tier MUST target `design`, and into one with a specification `specification`; otherwise the target MUST be `spec-sync` for an implementation or prototype downstream and `requirement` for any other.
C4: Each changed item MUST become one issue per target, titled `<ID>: upstream change in <project> <version>` (with ` (design)` for a design issue), with `--spec-ref <ID>`, `--spec-version <version>` and a body starting `Upstream. <project>@<version> · <ID> (since <from>)` followed by the item's changes.
C5: A feature whose front matter says `design: none` MUST get no design issue.
C6: A design issue MUST list the design items the change makes suspect, and the specification issue for the same item MUST depend on the design issue.
C7: Without `--file`, handoff MUST print the planned issues as a dry run with `to`, `tier` and `targets`; with `--file` it MUST create them and print `{"created": […]}`.
C8: `sio reconcile` MUST refuse a manifest with no `upstream` (`no upstream declared in the manifest`) and MUST compare the first upstream's current version with its `pin`, else the manifest's `specVersion`, else `0.0.0`.
C9: When the upstream has no version or equals the pin, reconcile MUST print `"behind": false`; otherwise it MUST plan the intake for the changes since the pin, as handoff does.
