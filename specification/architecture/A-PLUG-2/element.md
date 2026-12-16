---
id: A-PLUG-2
title: Plugin build steps
status: active
version: 0.7.2
rev: 2
page: ARCH.PLUG
slot: elements
order: 2
realizes: [F-PLUG-8, F-PLUG-2]
level: module
reverse_engineered: true
hash: 0cdf355925f1
refs: [A-PLUG-3, A-PLUG-4]
---

P1: provides: `scripts/build_plugin.py --runtime DIR` (SpecItOut), `scripts/build_vibeitout.py --runtime DIR` (VibeItOut), `scripts/build_sio_vault.py --runtime DIR` (SIO-Vault)
U1: uses A-PLUG-4 — `scripts/policy.py audit` in the SpecItOut and VibeItOut stages
U2: uses A-PLUG-3 — the staged launchers they smoke-test
U3: uses `shared/scripts/build_common.py` — the helpers the SpecItOut and VibeItOut steps share (front matter, generating skills and agents with the orphan-agent check, agent checks, skill front-matter check with optional word budgets or line limit, runtime bundle, policy audit)
K1: A plugin build step MUST run only inside its stage, never in the source tree.
K2: A plugin build step MUST exit 1 when it found any problem.
K3: A plugin's generated agents and skills MUST NOT change when a helper they share is moved or changed, unless the plugin's own sources change.
D1: owns: the stage's `lib/specitout`, `agents/*.md` and `skills/` (generated)
