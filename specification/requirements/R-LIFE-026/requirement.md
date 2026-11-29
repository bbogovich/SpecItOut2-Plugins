---
id: R-LIFE-026
title: Command routing by project kind
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-10]
reverse_engineered: true
hash: de741acb5b03
---

C1: `route.sh <command> [args…]` MUST look for `.specitout/sdd.json` from the working directory up, and in a folder holding only `.specitout/docs.json` MUST read the manifest of the git repository it is a worktree of.
C2: When the manifest found has `"kind": "prototype"`, `route.sh` MUST run VibeItOut's launcher, renaming `sio` and `sio-*` to `vio` and `vio-*`; otherwise, or with no project, it MUST run SpecItOut's `bin/<command>`.
C3: VibeItOut MUST be looked for in `$SPECITOUT_VIBEITOUT_ROOT`, then beside the plugin, then as `vibeitout/current`, then as the newest `vibeitout/<version>`, taking the first that has the command.
C4: With no VibeItOut found in a prototype, `route.sh` MUST print a JSON error naming `vibeitout@specitout-plugins` and exit 2.
C5: `SIO_ROUTE_PRINT=1` MUST print the chosen launcher instead of running it.
C6: `bin/sio` MUST send `env`, `init`, `context`, `change`, `handoff`, `reconcile` and `source` to `scripts/lifecycle.py`; `items`, `correct`, `release`, `coverage`, `plan` and `config` to `scripts/stages.py`; `proto` to `scripts/promote.py`; `templates` to `scripts/templates.py`; and every other command to the bundled client.
