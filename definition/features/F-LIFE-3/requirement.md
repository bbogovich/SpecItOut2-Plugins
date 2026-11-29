---
id: F-LIFE-3
title: Read the project and an issue's context
status: active
version: 0.2.0
rev: 0
page: FEAT.LIFE
slot: features
order: 999
source: [SRC-15, SRC-12]
reverse_engineered: true
hash: ed1fbce7c035
---

G1: An agent addressed by an issue number needs the project's tiers and the items the issue cites, without reading the repository layout or every page.
C1: An agent reads the project's kind, tiers, versions, upstream and review preset as JSON (`sio env`), from any folder inside the project or its docs worktree.
C2: An agent loads one issue's bundle (`sio context <issue>`): the issue, each item it cites as that tier shows it, and the versions read.
AC1: `sio env` run in a subfolder of a project prints the same JSON as at its root.
AC2: `sio context <n>` prints the issue's title line and body, then one section per cited item, ending with a `sources:` line.
