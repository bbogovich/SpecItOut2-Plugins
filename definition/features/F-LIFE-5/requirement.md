---
id: F-LIFE-5
title: Hand changes downstream and reconcile with upstream
status: active
version: 0.2.0
rev: 0
page: FEAT.LIFE
slot: features
order: 999
source: [SRC-6, SRC-4, SRC-18]
reverse_engineered: true
hash: 6847db816766
---

G1: When an upstream tier releases, the next tier must receive one intake issue per changed item, stamped with the version it came from, and a downstream project must be able to tell when it has fallen behind.
C1: After a release, the developer hands the changed items of one tier downstream (`sio handoff --to <project>`), one issue per changed item, as a dry run until `--file`.
C2: A definition handed into a project with a design tier files a `design` issue for each changed feature with a UI, and the specification's requirement issue depends on it.
C3: A downstream project compares its pin with its upstream's current version (`sio reconcile`) and files the missing intake.
AC1: A handoff of a definition holding a feature with a UI and one marked `design: none — <reason>` plans a design issue only for the first, and a requirement issue for each.
AC2: Each intake issue carries the upstream version in `--spec-version` and its title names the upstream project and version.
AC3: `sio reconcile` in a project whose pin equals the upstream version prints `"behind": false`.
