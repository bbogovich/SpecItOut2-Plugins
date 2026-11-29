---
id: ADR-LIFE-4
title: Launchers route by project kind
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: decisions
order: 999
reverse_engineered: true
hash: a2e979bee449
---

D1: Every command on the PATH (`sio`, `sio-docs`, `sio-policy`, `sio-cost`) is a wrapper that runs `route.sh`, which picks the plugin by the project's kind.
O1: rejected: symlinks to one plugin's launcher — they shadow the other plugin in a project of its kind.
C1: A prototype's docs worktree routes by the manifest of the repository it is a worktree of.
C2: `check_setup.sh` reports any other entry under those names as stale.
