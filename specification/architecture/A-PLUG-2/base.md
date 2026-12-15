---
id: A-PLUG-2
title: Plugin build steps
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: elements
order: 2
realizes: [F-PLUG-8, F-PLUG-2]
level: module
reverse_engineered: true
hash: 04126d676262
---

P1: provides: `scripts/build_plugin.py --runtime DIR` (SpecItOut), `scripts/build_vibeitout.py --runtime DIR` (VibeItOut), `scripts/build_sio_vault.py --runtime DIR` (SIO-Vault)
U1: uses A-PLUG-4 — `scripts/policy.py audit` in the SpecItOut and VibeItOut stages
U2: uses A-PLUG-3 — the staged launchers they smoke-test
K1: A plugin build step MUST run only inside its stage, never in the source tree.
K2: A plugin build step MUST exit 1 when it found any problem.
D1: owns: the stage's `lib/specitout`, `agents/*.md` and `skills/` (generated)
<!-- file: prose.md -->
One script per plugin, removed from the release after it has run. SpecItOut's and VibeItOut's generate agents
and skills; SIO-Vault's bundles only the vault's part of the runtime.
