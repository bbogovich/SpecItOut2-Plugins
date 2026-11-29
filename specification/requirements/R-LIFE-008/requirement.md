---
id: R-LIFE-008
title: Project discovery and sio env
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-3]
reverse_engineered: true
hash: 2d0224a8fca8
---

C1: Every lifecycle command MUST find its project as the nearest folder, from the working directory up, holding `.specitout/sdd.json`.
C2: A folder holding only `.specitout/docs.json` (a prototype's docs worktree) MUST resolve to the main worktree of the same git repository when that holds `.specitout/sdd.json`.
C3: With no project found, a command MUST stop with `not inside a SpecItOut project (no .specitout/sdd.json); run the sdd-init skill`.
C4: `sio env` MUST print JSON with `root`, `project`, `kind` (always a list), `tiers`, `forge`, `review`, `upstream`, `pin` (the manifest's `specVersion`), `actor` (from `SPECITOUT_ACTOR`) and `tool` (the `sio-docs` and `sio` commands).
C5: Each entry of `tiers` MUST give the tier's absolute `repository`, its `source`, `version` (the content of its `VERSION` file, else the manifest's `pin`), `docs` and `docsPrefix`.
