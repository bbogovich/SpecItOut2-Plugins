---
id: A-LIFE-6
title: Host integration and routing
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: elements
order: 999
level: module
realizes: [F-LIFE-10]
reverse_engineered: true
hash: 46eeb8e4cf17
---

P1: provides: the dispatcher `SpecItOut/bin/sio`, which sends each command to its script or to the bundled client
P2: provides: `SpecItOut/scripts/route.sh`, which picks VibeItOut's or SpecItOut's launcher by project kind
P3: provides: `SpecItOut/scripts/check_setup.sh`, the per-host setup check and repair
P4: provides: the host files in `SpecItOut/hosts/` (Claude Code project settings, Qwen Code hooks, the OpenCode adapter)
U1: uses `scripts/policy.py` — the hook commands the host files and the adapter call
K1: Every `~/.local/bin` entry the setup check writes MUST be the same wrapper running `route.sh`.
K2: The OpenCode adapter MUST NOT fail a session: any error MUST allow the call.
