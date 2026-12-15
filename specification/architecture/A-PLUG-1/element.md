---
id: A-PLUG-1
title: Release builder
status: active
version: 0.5.8
rev: 1
page: ARCH.PLUG
slot: elements
order: 1
realizes: [F-PLUG-1, F-PLUG-2]
level: module
reverse_engineered: true
hash: 30c00326dc2e
refs: [A-PLUG-2, M-PLUG-1, M-PLUG-2, M-PLUG-3]
---

P1: provides: `./build.sh` and `python3 build.py`, building the three plugins into `release/`
P2: provides: `assemble`, `rename_commands`, `merge_registry`, `strip` and `same_tree` (tested by `tests/test_build.py`)
U1: uses A-PLUG-2 — each plugin's build step, run inside its stage
U2: uses M-PLUG-1 — each plugin's version
U3: uses M-PLUG-2 — the registries it merges
K1: The release builder MUST use only the Python standard library.
K2: The release builder MUST NOT write into the plugin source folders, `shared/` or `runtime/`.
K3: The release builder MUST NOT ship any `scripts/build_*.py` of a staged plugin, including the shared `build_common.py`.
D1: owns: `release/.staging/`, `release/<plugin>/<version>/`, `release/<plugin>/current`, `release/.claude-plugin/marketplace.json` (M-PLUG-3)
