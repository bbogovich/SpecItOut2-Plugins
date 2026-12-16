---
id: R-PLUG-002
title: Staging a plugin from its folder and shared/
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 2
source: [F-PLUG-2]
constrained_by: [A-PLUG-1]
requires: [R-PLUG-001]
reverse_engineered: true
hash: 847ce8db19cf
pins: [specification@0.7.1]
---

C1: The release builder MUST copy every file of a plugin's own folder into its stage, except files inside `__pycache__` folders, `.DS_Store` files and `*.pyc` files.
C2: For `specitout` and `vibeitout` the release builder MUST also copy every file of `shared/` except `README.md` and `policies/registry.json`.
C3: The release builder MUST NOT add any file of `shared/` to `sio-vault`.
C4: A path present both in the plugin's folder and in `shared/` MUST fail staging with `<plugin>: in both <Folder>/ and shared/ (one home each): <paths>`, listing at most eight paths followed by ` …`.
C5: Copied files MUST keep their permission bits.
C6: Staging MUST NOT modify the plugin folders or `shared/`.
