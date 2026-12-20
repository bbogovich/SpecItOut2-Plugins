---
id: F-ISSUE-10
title: Issues citing a screen without a mockup are not ready
status: active
version: 0.7.0
rev: 0
page: FEAT.ISSUE
slot: features
order: 10
hash: 646f9cd4c4a0
source: [SRC-24]
requires: [F-DOCS-12, F-ISSUE-3, F-ISSUE-5]
---

G1: Nothing is built from a screen nobody has drawn: an implementation issue that cites a screen or dialog with neither a mockup nor an exemption cannot reach `ready` or the work queue.
C1: The issue client finds the screens an issue cites: its spec-refs to `SCR-` and `DLG-` items, and the design items named in the `design` key of each requirement it cites.
C2: Moving an implementation issue to `ready` (at creation or with `issues label --set ready`) and queueing it with `--action implement` (planned or not) are refused while the project's design tier names a mockup pack and a cited screen has neither a mockup nor an exemption.
C3: The refusal names every such screen, and the requirement through which it was cited, and says how to fix it; nothing is changed, and in a batch no issue is queued.
C4: There is no override flag: the remedy is a mockup, or an exemption with its reason, which is recorded in the design tier where the audit sees it.
C5: The gate is made by the issue operations, so `vio issues`, `sio issues` and the HTTP API refuse alike, in VibeItOut prototypes and SpecItOut projects with a design tier.
AC1: With the pack named, `vio issues create --type feature … --spec-ref R-X-001 --label ready`, where R-X-001 says `design: [SCR-X-01.E2]` and SCR-X-01 has no mockup, is refused with `mockups_missing` naming `SCR-X-01 (via R-X-001)`, and no issue is created.
AC2: A design tier that names no pack refuses nothing.
