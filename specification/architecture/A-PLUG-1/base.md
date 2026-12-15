---
id: A-PLUG-1
title: Release builder
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: elements
order: 1
realizes: [F-PLUG-1, F-PLUG-2]
level: module
reverse_engineered: true
hash: faabd23d96e6
---

P1: provides: `./build.sh` and `python3 build.py`, building the three plugins into `release/`
P2: provides: `assemble`, `rename_commands`, `merge_registry`, `strip` and `same_tree` (tested by `tests/test_build.py`)
U1: uses A-PLUG-2 — each plugin's build step, run inside its stage
U2: uses M-PLUG-1 — each plugin's version
U3: uses M-PLUG-2 — the registries it merges
K1: The release builder MUST use only the Python standard library.
K2: The release builder MUST NOT write into the plugin source folders, `shared/` or `runtime/`.
D1: owns: `release/.staging/`, `release/<plugin>/<version>/`, `release/<plugin>/current`, `release/.claude-plugin/marketplace.json` (M-PLUG-3)
<!-- file: prose.md -->
`build.py` at the repository root, with `build.sh` as its shell entry. It knows the three plugins, their source
folders, whether they take `shared/`, and their build-step scripts (`PLUGINS`), and the command prefix of each
plugin's copy of shared/ (`COMMANDS`).
