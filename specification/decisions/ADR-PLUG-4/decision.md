---
id: ADR-PLUG-4
title: Shared sources name SpecItOut's commands; VibeItOut's are renamed at build
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: decisions
order: 4
reverse_engineered: true
hash: 40a4293e7366
---

D1: shared/ names SpecItOut's commands (`sio`, `sio-docs`, `sio-policy`, `sio-cost`, `sio-delegate`); VibeItOut's release renames them to `vio…` while it is staged.
O1: rejected: the same command names in both plugins — the two plugins' commands could not be told apart on one PATH or in one session.
O2: rejected: a second copy of shared/ with VibeItOut's names — two homes for each file.
C1: shared/ files must name the commands in a form the renaming recognizes (R-PLUG-003.C2, C3).
C2: Templates keep `sio`, because both plugins write them into SpecItOut repositories.
C3: `route.sh` lets one `~/.local/bin` name reach either plugin (R-PLUG-012).
