---
id: A-PLUG-3
title: Launchers
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: elements
order: 3
realizes: [F-PLUG-3, F-PLUG-7]
level: module
reverse_engineered: true
hash: f274aea49280
---

P1: provides: `bin/sio-docs`, `bin/sio-policy`, `bin/sio-cost`, `bin/sio-delegate` and `bin/_py.sh` (shared/), `bin/sio` and `bin/sio-opencode` (SpecItOut), `bin/sio-vault-opencode` (SIO-Vault)
P2: provides: `scripts/route.sh <command>` and `scripts/check_setup.sh [--repair] [--host H] [dir]` (SpecItOut)
U1: uses A-PLUG-4 — `sio-policy`
U2: uses A-PLUG-5 — `sio-delegate`
U3: uses A-PLUG-6 — `sio-cost`
U4: uses A-PLUG-7 — the `*-opencode` launchers
U5: uses A-PLUG-8 — every `sio` command not handled by a script
K1: The launchers MUST be POSIX shell scripts that work through symbolic links.
K2: The launchers MUST use the plugin's bundled `lib/specitout` when it exists.
D1: owns: the `~/.local/bin` wrappers written by `check_setup.sh --repair`; the managed block in the host's global instructions file
