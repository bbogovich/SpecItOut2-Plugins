---
id: R-PLUG-012
title: Routing commands by project kind
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 12
source: [F-PLUG-3]
constrained_by: [A-PLUG-3]
requires: [R-PLUG-011]
reverse_engineered: true
hash: 644393629eec
pins: [specification@0.5.1]
---

C1: `scripts/route.sh <command> [args…]` MUST look for the nearest `.specitout/sdd.json` from the working directory upwards.
C2: A folder with `.specitout/docs.json` and no `sdd.json` MUST end the search, taking the `sdd.json` of the repository whose git common directory it shares when there is one.
C3: When the manifest found has `"kind": "prototype"`, `route.sh` MUST rename a `sio` or `sio-…` command to `vio` or `vio-…` and run VibeItOut's launcher; otherwise, or without a project, it MUST run SpecItOut's `bin/<command>`.
C4: `route.sh` MUST look for VibeItOut in `$SPECITOUT_VIBEITOUT_ROOT`, then `../vibeitout` beside the plugin root, then `../../vibeitout/current`, then the newest other `../../vibeitout/<version>/`, taking the first with an executable `bin/<command>`.
C5: When no VibeItOut launcher is found, `route.sh` MUST print a JSON `error` naming `SPECITOUT_VIBEITOUT_ROOT` on standard error and exit 2.
C6: A missing target launcher MUST exit 2 with `route.sh: no launcher <path>`, and a call without a command MUST print its usage and exit 2.
C7: With `SIO_ROUTE_PRINT=1`, `route.sh` MUST print the chosen launcher's path instead of running it.
